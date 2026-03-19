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

class AddCartRequest(BaseModel):
    productId: int

class CartItem(BaseModel):
    id: int
    productId: int
    title: str
    unitPrice: float = Field(..., ge=0.01, description="Snapshot price")
    addedAt: datetime

class Cart(BaseModel):
    userId: int
    items: list[CartItem] = []
    totalPrice: float = Field(default=0.0, ge=0.0)