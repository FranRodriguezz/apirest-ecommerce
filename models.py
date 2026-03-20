"""
Definición de los modelos de datos (ORM) para la base de datos relacional.
Mapea las entidades del dominio a tablas físicas utilizando SQLAlchemy.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class ProductDB(Base):
    """
    Modelo de persistencia para los productos del catálogo.
    Almacena la información descriptiva y los metadatos de creación/actualización.
    """
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sellerId = Column(Integer, index=True)
    title = Column(String, index=True)
    description = Column(String)
    price = Column(Float)
    createdAt = Column(DateTime)
    updatedAt = Column(DateTime)


class CartDB(Base):
    """
    Modelo de persistencia para el carrito de compras de un usuario.
    Se define una relación uno-a-uno implícita con el usuario (userId opera como clave primaria).
    Gestiona la relación de cascada con los ítems asociados.
    """
    __tablename__ = "carts"

    userId = Column(Integer, primary_key=True, index=True)
    totalPrice = Column(Float, default=0.0)

    items = relationship("CartItemDB", back_populates="cart", cascade="all, delete-orphan")


class CartItemDB(Base):
    """
    Modelo de persistencia para los ítems individuales dentro de un carrito.
    Mantiene un registro estático (snapshot) del precio y título del producto al momento de ser agregado.
    """
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)
    userId = Column(Integer, ForeignKey("carts.userId"), index=True)
    productId = Column(Integer, index=True)
    title = Column(String)
    unitPrice = Column(Float)
    addedAt = Column(DateTime)

    cart = relationship("CartDB", back_populates="items")