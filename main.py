import http
from datetime import datetime
from fastapi import FastAPI, status, HTTPException, Response, Request
from fastapi.responses import JSONResponse

from schemas import (
    CreateProductRequest, UpdateProductRequest, Product, ProductResponse,
    AddCartItemRequest, CartItem, Cart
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
carts_db = []
cart_id_counter = 1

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

@app.post("/carts", status_code=status.HTTP_201_CREATED)
def create_cart():
    global cart_id_counter
    
    new_cart = Cart(id=cart_id_counter, items=[], total=0.0)
    carts_db.append(new_cart)
    cart_id_counter += 1
    
    return {"data": new_cart}


@app.get("/carts/{id}")
def get_cart(id: int):
    cart = next((c for c in carts_db if c.id == id), None)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")
        
    return {"data": cart}


@app.post("/carts/{id}/items")
def add_item_to_cart(id: int, item_in: AddCartItemRequest):
    # Validar que exista el carrito
    cart = next((c for c in carts_db if c.id == id), None)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")
    
    # Validar que exista el producto en el catálogo
    product = next((p for p in fake_db if p.id == item_in.productId), None)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    # Buscar si el producto ya estaba en el carrito
    existing_item = next((i for i in cart.items if i.productId == item_in.productId), None)
    
    if existing_item:
        # Si ya estaba, se suma la cantidad
        existing_item.quantity += item_in.quantity
    else:
        # Si es nuevo, se agrega congelando el precio actual
        new_item = CartItem(
            productId=item_in.productId,
            quantity=item_in.quantity,
            unitPrice=product.price
        )
        cart.items.append(new_item)

    # Recalcular el total del carrito
    cart.total = sum(i.quantity * i.unitPrice for i in cart.items)
    
    return {"data": cart}

@app.delete("/carts/{id}/items/{productId}")
def remove_item_from_cart(id: int, productId: int):
    # Validar que exista el carrito
    cart = next((c for c in carts_db if c.id == id), None)
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")
    
    # Validar que el producto realmente esté adentro de ese carrito
    existing_item = next((i for i in cart.items if i.productId == productId), None)
    if not existing_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found in cart")
        
    # Filtrar la lista para dejar todos los ítems MENOS el que queremos borrar
    cart.items = [i for i in cart.items if i.productId != productId]
    
    # Recalcular el total con los ítems que quedaron
    cart.total = sum(i.quantity * i.unitPrice for i in cart.items)
    
    return {"data": cart}