import http
from datetime import datetime
from fastapi import FastAPI, status, HTTPException, Response, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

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

# --- MOLDES DE DATOS (SCHEMAS) ---

class CreateProductRequest(BaseModel):
    sellerId: int
    title: str
    description: str
    price: float = Field(..., ge=0.01, description="Price in USD, rounded to 2 decimal places")

class UpdateProductRequest(BaseModel):
    title: str
    description: str
    price: float = Field(..., ge=0.01)

class Product(BaseModel):
    id: int
    sellerId: int
    title: str
    description: str
    price: float = Field(..., ge=0.01)
    createdAt: datetime
    updatedAt: datetime

class ProductResponse(BaseModel):
    data: Product

# --- BASE DE DATOS FALSA (Temporal) ---
fake_db = []
product_id_counter = 1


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