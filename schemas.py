from datetime import datetime
from pydantic import BaseModel, Field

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

class AddCartItemRequest(BaseModel):
    productId: int
    quantity: int = Field(..., ge=1, description="Quantity must be at least 1")

class CartItem(BaseModel):
    productId: int
    quantity: int
    unitPrice: float

class Cart(BaseModel):
    id: int
    items: list[CartItem] = []
    total: float = 0.0