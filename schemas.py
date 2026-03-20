"""
Definición de los esquemas de validación de datos utilizando Pydantic.
Establece los contratos de entrada (requests) y salida (responses) de la API,
asegurando la correcta serialización y validación de tipos.
"""

from datetime import datetime
from pydantic import BaseModel, Field

class CreateProductRequest(BaseModel):
    """Esquema de validación para la creación de un nuevo producto en el catálogo."""
    sellerId: int
    title: str
    description: str
    price: float = Field(..., ge=0.01, description="Price in USD, rounded to 2 decimal places")

class UpdateProductRequest(BaseModel):
    """Esquema de validación para la actualización de un producto existente."""
    title: str
    description: str
    price: float = Field(..., ge=0.01)

class Product(BaseModel):
    """Esquema representativo de la entidad Producto completa."""
    id: int
    sellerId: int
    title: str
    description: str
    price: float = Field(..., ge=0.01)
    createdAt: datetime
    updatedAt: datetime

class ProductResponse(BaseModel):
    """Esquema de respuesta estándar que envuelve la entidad Producto."""
    data: Product

class AddCartRequest(BaseModel):
    """Esquema de validación para la solicitud de agregado de un producto al carrito."""
    productId: int

class CartItem(BaseModel):
    """Esquema representativo de un ítem individual dentro de un carrito de compras."""
    id: int
    productId: int
    title: str
    unitPrice: float = Field(..., ge=0.01, description="Snapshot price")
    addedAt: datetime

class Cart(BaseModel):
    """Esquema representativo del carrito de compras de un usuario, incluyendo sus ítems y total."""
    userId: int
    items: list[CartItem] = []
    totalPrice: float = Field(default=0.0, ge=0.0)