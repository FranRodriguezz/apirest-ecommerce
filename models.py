from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class ProductDB(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sellerId = Column(Integer, index=True)
    title = Column(String, index=True)
    description = Column(String)
    price = Column(Float)
    createdAt = Column(DateTime)
    updatedAt = Column(DateTime)


class CartDB(Base):
    __tablename__ = "carts"

    # Se asume un carrito por usuario, por lo que userId funciona como Primary Key
    userId = Column(Integer, primary_key=True, index=True)
    totalPrice = Column(Float, default=0.0)

    # Relación uno-a-muchos con CartItemDB. 
    # cascade="all, delete-orphan" asegura que si se borra el carrito, se borran sus ítems.
    items = relationship("CartItemDB", back_populates="cart", cascade="all, delete-orphan")


class CartItemDB(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)
    userId = Column(Integer, ForeignKey("carts.userId"), index=True)
    productId = Column(Integer, index=True)
    title = Column(String)
    unitPrice = Column(Float)
    addedAt = Column(DateTime)

    # Relación inversa hacia el carrito
    cart = relationship("CartDB", back_populates="items")