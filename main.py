import http
import os
import uvicorn
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, status, HTTPException, Response, Request, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from loguru import logger

# Importaciones locales
from schemas import (
    CreateProductRequest, UpdateProductRequest, ProductResponse,
    AddCartRequest
)
from database import engine, SessionLocal, Base
from models import ProductDB, CartDB, CartItemDB

# Se cargan las variables de entorno justo antes de arrancar con la lógica
load_dotenv()

# Crea las tablas en la base de datos si no existen
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="eCommerce Products Service API",
    version="2.0.0"
)

# --- DEPENDENCIA DE BASE DE DATOS ---

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- MANEJADOR DE ERRORES RFC 7807 ---

@app.exception_handler(HTTPException)
async def rfc7807_exception_handler(request: Request, exc: HTTPException):
    # Se registra el error en la consola
    logger.error(f"Error {exc.status_code} en {request.url.path}: {exc.detail}")

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "type": "about:blank",
            "title": http.HTTPStatus(exc.status_code).phrase.title(),
            "status": exc.status_code,
            "detail": exc.detail,
            "instance": request.url.path
        },
        headers={"Content-Type": "application/problem+json"}
    )

# --- ENDPOINTS DE PRODUCTOS ---

@app.post("/products", status_code=status.HTTP_201_CREATED, response_model=ProductResponse)
def create_product(product_in: CreateProductRequest, db: Session = Depends(get_db)):
    now = datetime.now()
    new_product = ProductDB(
        sellerId=product_in.sellerId,
        title=product_in.title,
        description=product_in.description,
        price=product_in.price,
        createdAt=now,
        updatedAt=now
    )
    db.add(new_product)
    db.commit()
    db.refresh(new_product)

    logger.info(f"Nuevo producto creado exitosamente: ID {new_product.id} - {new_product.title}")

    return {"data": new_product}

@app.get("/products")
def get_products(db: Session = Depends(get_db)):
    products = db.query(ProductDB).order_by(ProductDB.id.asc()).all()
    return {"data": products}

@app.get("/products/{id}")
def get_product(id: int, db: Session = Depends(get_db)):
    product = db.query(ProductDB).filter(ProductDB.id == id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return {"data": product}

@app.put("/products/{id}")
def update_product(id: int, product_in: UpdateProductRequest, db: Session = Depends(get_db)):
    product = db.query(ProductDB).filter(ProductDB.id == id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    product.title = product_in.title
    product.description = product_in.description
    product.price = product_in.price
    product.updatedAt = datetime.now()
    
    db.commit()
    db.refresh(product)
    return {"data": product}

@app.delete("/products/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(id: int, db: Session = Depends(get_db)):
    product = db.query(ProductDB).filter(ProductDB.id == id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    # Requerimiento: Eliminar ítems de carrito asociados a este producto
    affected_items = db.query(CartItemDB).filter(CartItemDB.productId == id).all()
    affected_cart_ids = {item.userId for item in affected_items}
    
    for item in affected_items:
        db.delete(item)
    
    db.flush() # Sincroniza el borrado de items antes de recalcular totales
    
    # Recalcular el total de los carritos afectados
    for cart_id in affected_cart_ids:
        cart = db.query(CartDB).filter(CartDB.userId == cart_id).first()
        if cart:
            cart.totalPrice = sum(i.unitPrice for i in cart.items)
    
    db.delete(product)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- ENDPOINTS DE CARRITO ---

@app.get("/cart/{userId}")
def get_cart(userId: int, db: Session = Depends(get_db)):
    cart = db.query(CartDB).filter(CartDB.userId == userId).first()
    if not cart:
        return {"data": {"userId": userId, "items": [], "totalPrice": 0.0}}
    
    # Ordenamiento requerido por spec
    cart.items.sort(key=lambda x: (x.addedAt, x.id), reverse=True)
    return {"data": cart}

@app.delete("/cart/{userId}", status_code=status.HTTP_204_NO_CONTENT)
def wipe_cart(userId: int, db: Session = Depends(get_db)):
    cart = db.query(CartDB).filter(CartDB.userId == userId).first()
    if cart:
        for item in cart.items:
            db.delete(item)
        cart.totalPrice = 0.0
        db.commit()
        
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.post("/cart/{userId}/items", status_code=status.HTTP_201_CREATED)
def add_item_to_cart(userId: int, item_in: AddCartRequest, db: Session = Depends(get_db)):
    product = db.query(ProductDB).filter(ProductDB.id == item_in.productId).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        
    cart = db.query(CartDB).filter(CartDB.userId == userId).first()
    if not cart:
        cart = CartDB(userId=userId, totalPrice=0.0)
        db.add(cart)
        db.flush()
        
    new_item = CartItemDB(
        userId=userId,
        productId=product.id,
        title=product.title,
        unitPrice=product.price,
        addedAt=datetime.now()
    )
    db.add(new_item)
    db.flush()
    
    cart.totalPrice += product.price
    
    db.commit()
    db.refresh(new_item)
    
    return {"data": new_item}

@app.delete("/cart/{userId}/items/{cartItemId}", status_code=status.HTTP_204_NO_CONTENT)
def remove_item_from_cart(userId: int, cartItemId: int, db: Session = Depends(get_db)):
    cart = db.query(CartDB).filter(CartDB.userId == userId).first()
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found in user's cart")
        
    item_to_delete = next((i for i in cart.items if i.id == cartItemId), None)
    if not item_to_delete:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found in user's cart")
        
    # Se elimina el ítem de la base de datos
    db.delete(item_to_delete)
    
    # Se resta el valor directamente del total para evitar problemas de caché del ORM
    cart.totalPrice -= item_to_delete.unitPrice
    
    # Se previene que el total quede en números negativos por error de decimales
    if cart.totalPrice < 0:
        cart.totalPrice = 0.0
        
    db.commit()
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)

# --- INICIO DEL SERVIDOR ---
if __name__ == "__main__":
    # Se leen las variables requeridas por el TP, aplicando los defaults exigidos
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8080))
    environment = os.getenv("ENVIRONMENT", "development")
    
    # Si se esta en desarrollo, activamos el reload automático
    is_reload = environment == "development"
    
    uvicorn.run("main:app", host=host, port=port, reload=is_reload)