from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    ForeignKey, DateTime, Text, JSON
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    address = Column(Text)
    dietary_preference = Column(String(50))
    allergens = Column(Text)
    budget = Column(Float)


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(100), primary_key=True)
    name = Column(String(255), nullable=False)
    city = Column(String(100))
    cuisine = Column(String(255))
    description = Column(Text)
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String(100))
    is_open = Column(Boolean, default=True)
    price_band = Column(Integer)

    dishes = relationship("Dish", back_populates="restaurant")


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(100), primary_key=True)
    restaurant_id = Column(
        String(100),
        ForeignKey("restaurants.id"),
        nullable=False
    )
    name = Column(String(255), nullable=False)
    veg_type = Column(String(50))
    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer)
    allergens = Column(JSON)
    price = Column(Float, nullable=False)
    prep_minutes = Column(Integer)
    rating = Column(Float)

    restaurant = relationship("Restaurant", back_populates="dishes")


class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    restaurant_id = Column(String(100), ForeignKey("restaurants.id"), nullable=False)
    status = Column(String(30), default="active")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    items = relationship("CartItem", back_populates="cart")


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True)
    cart_id = Column(Integer, ForeignKey("carts.id"), nullable=False)
    dish_id = Column(String(100), ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, nullable=False)

    cart = relationship("Cart", back_populates="items")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    restaurant_id = Column(String(100), ForeignKey("restaurants.id"), nullable=False)
    total_amount = Column(Float, nullable=False)
    status = Column(String(30), default="placed")
    delivery_address = Column(Text, nullable=False)
    eta_minutes = Column(Integer)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    dish_id = Column(String(100), ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(String(100), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    cart_id = Column(Integer, ForeignKey("carts.id"), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False)