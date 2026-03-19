import http
from datetime import datetime
from fastapi import FastAPI, status, HTTPException, Response, Request
from fastapi.responses import JSONResponse

from schemas import (
    CreateProductRequest, UpdateProductRequest, Product, ProductResponse,
    AddCartRequest, CartItem, Cart
)

app = FastAPI(
    title="eCommerce Products Service API",
    version="2.0.0"
)

@app.exception_handler(HTTPException)
async def rfc7807_exception_handler(request: Request, exc: HTTPException):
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

# --- BASE DE DATOS FALSA (Temporal) ---

fake_db = []
product_id_counter = 1
carts_db = {}
cart_item_id_counter = 1

# --- ENDPOINTS ---

@app.get("/ping")
def ping():
    return {"message": "¡Servidor funcionando!"}

# --- NUEVO ENDPOINT ---

@app.post("/products", status_code=status.HTTP_201_CREATED, response_model=ProductResponse)
def create_product(product_in: CreateProductRequest):
    global product_id_counter
    
    now = datetime.now()
    
    # Ensamble de el producto final combinando lo que mandó el usuario con el ID y fechas generadas
    new_product = Product(
        id=product_id_counter,
        sellerId=product_in.sellerId,
        title=product_in.title,
        description=product_in.description,
        price=product_in.price,
        createdAt=now,
        updatedAt=now
    )
    
    fake_db.append(new_product)
    product_id_counter += 1
    
    # El TP exige que la respuesta esté envuelta en un objeto "data"
    return {"data": new_product}

@app.get("/products")
def get_products():
    # El spec pide ordenar por ID ascendente
    sorted_products = sorted(fake_db, key=lambda p: p.id)
    return {"data": sorted_products}


@app.get("/products/{id}")
def get_product(id: int):
    product = next((p for p in fake_db if p.id == id), None)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    return {"data": product}


@app.put("/products/{id}")
def update_product(id: int, product_in: UpdateProductRequest):
    product = next((p for p in fake_db if p.id == id), None)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    product.title = product_in.title
    product.description = product_in.description
    product.price = product_in.price
    product.updatedAt = datetime.now()
    
    return {"data": product}


@app.delete("/products/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(id: int):
    global fake_db
    
    product = next((p for p in fake_db if p.id == id), None)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    fake_db = [p for p in fake_db if p.id != id]
    
    # 204 No Content no debe devolver body
    return Response(status_code=status.HTTP_204_NO_CONTENT)

# --- ENDPOINTS DE CARRITO ---

@app.get("/cart/{userId}")
def get_cart(userId: int):
    # Si no existe, devolvemos un carrito vacío
    cart = carts_db.get(userId)
    if not cart:
        cart = Cart(userId=userId, items=[], totalPrice=0.0)
        
    # Ordenar por addedAt descendente, luego por id descendente
    cart.items.sort(key=lambda x: (x.addedAt, x.id), reverse=True)
    return {"data": cart}


@app.delete("/cart/{userId}", status_code=status.HTTP_204_NO_CONTENT)
def wipe_cart(userId: int):
    # Vacía el carrito si existe. Idempotente: si no existe, igual devuelve 204.
    if userId in carts_db:
        carts_db[userId].items = []
        carts_db[userId].totalPrice = 0.0
        
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/cart/{userId}/items", status_code=status.HTTP_201_CREATED)
def add_item_to_cart(userId: int, item_in: AddCartRequest):
    global cart_item_id_counter
    
    # Validar que exista el producto
    product = next((p for p in fake_db if p.id == item_in.productId), None)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        
    # Obtener o crear el carrito del usuario
    if userId not in carts_db:
        carts_db[userId] = Cart(userId=userId, items=[], totalPrice=0.0)
        
    cart = carts_db[userId]
    
    # Crear el ítem independiente (permite duplicados según spec)
    new_item = CartItem(
        id=cart_item_id_counter,
        productId=product.id,
        title=product.title,
        unitPrice=product.price,
        addedAt=datetime.now()
    )
    cart.items.append(new_item)
    cart_item_id_counter += 1
    
    # Recalcular total
    cart.totalPrice = sum(i.unitPrice for i in cart.items)
    
    # El YAML especifica que este endpoint devuelve el CartItem, no el Cart entero
    return {"data": new_item}


@app.delete("/cart/{userId}/items/{cartItemId}", status_code=status.HTTP_204_NO_CONTENT)
def remove_item_from_cart(userId: int, cartItemId: int):
    cart = carts_db.get(userId)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found in user's cart")
        
    # Validar que el ítem exista en este carrito específico
    existing_item = next((i for i in cart.items if i.id == cartItemId), None)
    if not existing_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found in user's cart")
        
    # Filtrar y recalcular
    cart.items = [i for i in cart.items if i.id != cartItemId]
    cart.totalPrice = sum(i.unitPrice for i in cart.items)
    
    return Response(status_code=status.HTTP_204_NO_CONTENT)