"""
Módulo principal de la API REST del eCommerce.
Gestiona el ciclo de vida de los productos y los carritos de compras de los usuarios,
implementando persistencia en base de datos y manejo de errores estandarizado (RFC 7807).
"""

import http
import os
import uvicorn
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, status, HTTPException, Response, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from loguru import logger

from schemas import (
    CreateProductRequest, UpdateProductRequest, ProductResponse,
    AddCartRequest
)
from database import engine, SessionLocal, Base
from models import ProductDB, CartDB, CartItemDB

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="eCommerce Products Service API",
    version="2.0.0"
)

# --- DEPENDENCIAS ---

def get_db():
    """
    Genera y provee una sesión de base de datos para el ciclo de vida de una petición.
    Garantiza el cierre de la conexión al finalizar la transacción.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- MANEJADORES DE ERRORES ---

@app.exception_handler(HTTPException)
async def rfc7807_exception_handler(request: Request, exc: HTTPException):
    """
    Intercepta las excepciones HTTP y formatea la respuesta de error siguiendo
    el estándar RFC 7807 (Problem Details for HTTP APIs).
    Registra el error en el sistema de logging.
    """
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
        media_type="application/problem+json"
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Atrapa los errores de validación de Pydantic y los transforma a RFC 7807.
    Incluye el campo 'instance' obligatorio según el estándar.
    """
    error_messages = []
    for err in exc.errors():
        field = str(err["loc"][-1]) if err.get("loc") else "field"
        error_messages.append(f"{field}: {err['msg']}")

    detail_string = "; ".join(error_messages)

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "type": "about:blank",
            "title": "Bad Request",
            "status": status.HTTP_400_BAD_REQUEST,
            "detail": detail_string,
            "instance": request.url.path
        },
        media_type="application/problem+json"
    )

# --- ENDPOINTS DE PRODUCTOS ---

@app.post("/products", status_code=status.HTTP_201_CREATED, response_model=ProductResponse)
def create_product(product_in: CreateProductRequest, db: Session = Depends(get_db)):
    """
    Crea un nuevo producto en el catálogo.
    Registra la fecha de creación y actualización automáticamente.
    """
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
    """
    Recupera la lista completa de productos del catálogo.
    Los resultados se ordenan de forma ascendente por su ID.
    """
    products = db.query(ProductDB).order_by(ProductDB.id.asc()).all()
    return {"data": products}

@app.get("/products/{id}")
def get_product(id: int, db: Session = Depends(get_db)):
    """
    Recupera los detalles de un producto específico mediante su ID.
    Retorna error 404 si el producto no existe.
    """
    product = db.query(ProductDB).filter(ProductDB.id == id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return {"data": product}

@app.put("/products/{id}")
def update_product(id: int, product_in: UpdateProductRequest, db: Session = Depends(get_db)):
    """
    Actualiza todos los campos mutables de un producto existente.
    Actualiza automáticamente la fecha de modificación (updatedAt).
    """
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
    """
    Elimina un producto del catálogo por su ID.
    Aplica borrado en cascada: elimina cualquier ítem de carrito asociado
    a este producto en toda la plataforma y recalcula los totales afectados.
    """
    product = db.query(ProductDB).filter(ProductDB.id == id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    affected_items = db.query(CartItemDB).filter(CartItemDB.productId == id).all()
    affected_cart_ids = {item.userId for item in affected_items}
    
    for item in affected_items:
        db.delete(item)
    
    db.flush()
    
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
    """
    Recupera el carrito de compras de un usuario.
    Los ítems devueltos se ordenan por fecha de adición descendente, y luego por ID descendente.
    Retorna un carrito vacío con total 0.0 si el usuario no posee registros.
    """
    cart = db.query(CartDB).filter(CartDB.userId == userId).first()
    if not cart:
        return {"data": {"userId": userId, "items": [], "totalPrice": 0.0}}
    
    cart.items.sort(key=lambda x: (x.addedAt, x.id), reverse=True)
    return {"data": cart}

@app.delete("/cart/{userId}", status_code=status.HTTP_204_NO_CONTENT)
def wipe_cart(userId: int, db: Session = Depends(get_db)):
    """
    Elimina todos los ítems contenidos en el carrito de un usuario.
    Operación idempotente (retorna 204 incluso si el carrito ya está vacío).
    """
    cart = db.query(CartDB).filter(CartDB.userId == userId).first()
    if cart:
        for item in cart.items:
            db.delete(item)
        cart.totalPrice = 0.0
        db.commit()
        
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.post("/cart/{userId}/items", status_code=status.HTTP_201_CREATED)
def add_item_to_cart(userId: int, item_in: AddCartRequest, db: Session = Depends(get_db)):
    """
    Agrega un producto al carrito de compras de un usuario.
    Crea el carrito si no existe previamente. 
    Guarda un 'snapshot' del precio del producto al momento de agregarlo.
    """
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
    """
    Elimina un ítem específico del carrito de un usuario utilizando su identificador único.
    Actualiza el precio total del carrito restando el costo congelado del ítem eliminado.
    """
    cart = db.query(CartDB).filter(CartDB.userId == userId).first()
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found in user's cart")
        
    item_to_delete = next((i for i in cart.items if i.id == cartItemId), None)
    if not item_to_delete:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found in user's cart")
        
    db.delete(item_to_delete)
    
    cart.totalPrice -= item_to_delete.unitPrice
    
    if cart.totalPrice < 0:
        cart.totalPrice = 0.0
        
    db.commit()
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)

# --- INICIO DEL SERVIDOR ---

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8080))
    environment = os.getenv("ENVIRONMENT", "development")
    
    is_reload = environment == "development"
    
    uvicorn.run("main:app", host=host, port=port, reload=is_reload)