import os
from typing import Optional
from uuid import uuid4
from datetime import datetime, timedelta, timezone

from fastapi.middleware.cors import CORSMiddleware

from fastapi import FastAPI, Depends, Query, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, sessionmaker

from database import engine
from models import (
    Restaurant, Dish, User,
    Cart, CartItem,
    Order, OrderItem, OrderConfirmation
)


app = FastAPI(
    title="Twiggy Genie Commerce API",
    version="1.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    os.getenv("FRONTEND_URL", ""),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- HOME ----------------

@app.get("/")
def home():
    return {"message": "Twiggy Genie Backend Running"}


# ---------------- RESTAURANTS ----------------


@app.get("/restaurants/search")
def search_restaurants(
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    open_only: bool = True,
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant)

    if city:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))

    if cuisine:
        preference = cuisine.strip().lower()

        # Dietary preferences should filter dishes, not cuisine names.
        if preference in ["veg", "vegetarian"]:
            query = query.join(
                Dish,
                Dish.restaurant_id == Restaurant.id
            ).filter(
                Dish.veg_type.ilike("veg")
            ).distinct()

        elif preference in ["jain"]:
            query = query.join(
                Dish,
                Dish.restaurant_id == Restaurant.id
            ).filter(
                Dish.jain_friendly.is_(True)
            ).distinct()

        elif preference in ["non-veg", "nonveg", "non vegetarian"]:
            query = query.join(
                Dish,
                Dish.restaurant_id == Restaurant.id
            ).filter(
                Dish.veg_type.ilike("non-veg")
            ).distinct()

        else:
            # Regular cuisine search, such as South Indian or Chinese.
            query = query.filter(
                Restaurant.cuisine.ilike(f"%{cuisine}%")
            )

    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)

    if open_only:
        query = query.filter(Restaurant.is_open.is_(True))

    restaurants = query.order_by(
        Restaurant.rating.desc()
    ).limit(limit).all()

    return {
        "count": len(restaurants),
        "restaurants": [
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "cuisine": r.cuisine,
                "rating": r.rating,
                "price_band": r.price_band,
                "open_hours": r.open_hours,
                "is_open": r.is_open
            }
            for r in restaurants
        ]
    }



@app.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(404, "Restaurant not found")

    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).order_by(Dish.rating.desc()).all()

    return {
        "restaurant": restaurant.name,
        "count": len(dishes),
        "dishes": [
            {
                "id": d.id,
                "name": d.name,
                "price": d.price,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "spice_level": d.spice_level,
                "allergens": d.allergens,
                "prep_minutes": d.prep_minutes,
                "rating": d.rating
            }
            for d in dishes
        ]
    }


# ---------------- CART ----------------

class AddToCartRequest(BaseModel):
    user_id: int
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


@app.post("/cart/add")
def add_to_cart(
    request: AddToCartRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == request.user_id
    ).first()

    if not user:
        raise HTTPException(404, "User not found")

    dish = db.query(Dish).filter(
        Dish.id == request.dish_id
    ).first()

    if not dish:
        raise HTTPException(404, "Dish not found")

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400, "Restaurant is closed")

    cart = db.query(Cart).filter(
        Cart.user_id == request.user_id,
        Cart.status == "active"
    ).first()

    if not cart:
        cart = Cart(
            user_id=request.user_id,
            restaurant_id=dish.restaurant_id,
            status="active"
        )
        db.add(cart)
        db.flush()

    if cart.restaurant_id != dish.restaurant_id:
        raise HTTPException(
            400,
            "Your cart contains items from another restaurant."
        )

    cart_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish.id
    ).first()

    if cart_item:
        if cart_item.quantity + request.quantity > 20:
            raise HTTPException(400, "Maximum quantity is 20 per dish")

        cart_item.quantity += request.quantity
    else:
        cart_item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=request.quantity
        )
        db.add(cart_item)

    # Invalidate previous confirmations after cart changes
    db.query(OrderConfirmation).filter(
        OrderConfirmation.cart_id == cart.id,
        OrderConfirmation.used.is_(False)
    ).update({"used": True})

    db.commit()
    db.refresh(cart_item)

    return {
        "message": "Dish added to cart successfully",
        "cart_id": cart.id,
        "dish_id": dish.id,
        "dish_name": dish.name,
        "quantity": cart_item.quantity,
        "price_per_item": dish.price
    }


@app.get("/cart/{user_id}")
def view_cart(
    user_id: int,
    db: Session = Depends(get_db)
):
    cart = db.query(Cart).filter(
        Cart.user_id == user_id,
        Cart.status == "active"
    ).first()

    if not cart:
        return {
            "message": "Your cart is empty",
            "items": [],
            "total_amount": 0
        }

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    items = []
    total_amount = 0

    for cart_item in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == cart_item.dish_id
        ).first()

        if dish:
            subtotal = dish.price * cart_item.quantity
            total_amount += subtotal

            items.append({
                "dish_id": dish.id,
                "name": dish.name,
                "quantity": cart_item.quantity,
                "price_per_item": dish.price,
                "subtotal": round(subtotal, 2)
            })

    return {
        "cart_id": cart.id,
        "restaurant_id": cart.restaurant_id,
        "items": items,
        "total_amount": round(total_amount, 2)
    }


# ---------------- ORDER PREVIEW AND PLACEMENT ----------------

class PreviewOrderRequest(BaseModel):
    user_id: int


class PlaceOrderRequest(BaseModel):
    user_id: int
    confirmation_id: str


@app.post("/orders/preview")
def preview_order(
    request: PreviewOrderRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == request.user_id
    ).first()

    if not user:
        raise HTTPException(404, "User not found")

    if not user.address:
        raise HTTPException(400, "Delivery address is missing")

    cart = db.query(Cart).filter(
        Cart.user_id == request.user_id,
        Cart.status == "active"
    ).first()

    if not cart:
        raise HTTPException(400, "Cart is empty")

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not cart_items:
        raise HTTPException(400, "Cart is empty")

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == cart.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400, "Restaurant is closed")

    user_allergens = {
        a.strip().lower()
        for a in (user.allergens or "").split(",")
        if a.strip()
    }

    items = []
    total = 0

    for item in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            raise HTTPException(400, "Dish not found")

        if user.dietary_preference == "veg" and dish.veg_type != "veg":
            raise HTTPException(400, "Dietary preference mismatch")

        if user.dietary_preference == "jain" and not dish.jain_friendly:
            raise HTTPException(400, "Dish is not Jain-friendly")

        if user_allergens.intersection(dish.allergens or []):
            raise HTTPException(
                400,
                f"Allergen conflict detected in {dish.name}"
            )

        subtotal = dish.price * item.quantity
        total += subtotal

        items.append({
            "dish_name": dish.name,
            "quantity": item.quantity,
            "subtotal": round(subtotal, 2)
        })

    if user.budget is not None and total > user.budget:
        raise HTTPException(400, "Order exceeds your budget")

    if total > 2000:
        raise HTTPException(400, "Order exceeds ₹2000 limit")

    db.query(OrderConfirmation).filter(
        OrderConfirmation.cart_id == cart.id,
        OrderConfirmation.used.is_(False)
    ).update({"used": True})

    confirmation = OrderConfirmation(
        id=str(uuid4()),
        user_id=user.id,
        cart_id=cart.id,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        used=False
    )

    db.add(confirmation)
    db.commit()

    return {
        "message": "Please review and confirm your order",
        "restaurant": restaurant.name,
        "items": items,
        "total_amount": round(total, 2),
        "delivery_address": user.address,
        "confirmation_id": confirmation.id,
        "expires_in_minutes": 10
    }


@app.post("/orders/place")
def place_order(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db)
):
    confirmation = db.query(OrderConfirmation).filter(
        OrderConfirmation.id == request.confirmation_id,
        OrderConfirmation.user_id == request.user_id
    ).with_for_update().first()

    if not confirmation:
        raise HTTPException(404, "Invalid confirmation ID")

    if confirmation.used:
        raise HTTPException(400, "Confirmation already used")

    if confirmation.expires_at < datetime.now(timezone.utc):
        raise HTTPException(400, "Confirmation expired")

    cart = db.query(Cart).filter(
        Cart.id == confirmation.cart_id,
        Cart.user_id == request.user_id,
        Cart.status == "active"
    ).with_for_update().first()

    if not cart:
        raise HTTPException(400, "Cart is no longer active")

    user = db.query(User).filter(
        User.id == request.user_id
    ).first()

    if not user:
        raise HTTPException(404, "User not found")

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == cart.restaurant_id
    ).first()

    if not restaurant or not restaurant.is_open:
        raise HTTPException(400, "Restaurant is closed")

    cart_items = db.query(CartItem).filter(
        CartItem.cart_id == cart.id
    ).all()

    if not cart_items:
        raise HTTPException(400, "Cart is empty")

    total = 0
    order_items = []
    prep_times = []

    for item in cart_items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish:
            raise HTTPException(400, "Dish not found")

        total += dish.price * item.quantity
        prep_times.append(dish.prep_minutes or 20)

        order_items.append({
            "dish_id": dish.id,
            "quantity": item.quantity,
            "price": dish.price
        })

    if user.budget is not None and total > user.budget:
        raise HTTPException(400, "Order exceeds your budget")

    if total > 2000:
        raise HTTPException(400, "Order exceeds ₹2000 limit")

    order = Order(
        user_id=request.user_id,
        restaurant_id=restaurant.id,
        total_amount=round(total, 2),
        status="placed",
        delivery_address=user.address,
        eta_minutes=max(prep_times) + 25
    )

    db.add(order)
    db.flush()

    for item in order_items:
        db.add(OrderItem(
            order_id=order.id,
            **item
        ))

    confirmation.used = True
    cart.status = "ordered"

    db.commit()
    db.refresh(order)

    return {
        "message": "Order placed successfully",
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount,
        "eta_minutes": order.eta_minutes
    }


# ---------------- ORDER TRACKING ----------------

@app.get("/orders/{order_id}")
def track_order(
    order_id: int,
    user_id: int = Query(...),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found for this user"
        )

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == order.restaurant_id
    ).first()

    order_items = db.query(OrderItem).filter(
        OrderItem.order_id == order.id
    ).all()

    items = []

    for item in order_items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        items.append({
            "dish_id": item.dish_id,
            "dish_name": dish.name if dish else "Unknown dish",
            "quantity": item.quantity,
            "price": item.price
        })

    return {
        "order_id": order.id,
        "status": order.status,
        "restaurant": restaurant.name if restaurant else "Unknown restaurant",
        "items": items,
        "total_amount": order.total_amount,
        "delivery_address": order.delivery_address,
        "eta_minutes": order.eta_minutes,
        "created_at": (
            order.created_at.isoformat()
            if order.created_at else None
        )
    }


# ---------------- ORDER CANCELLATION ----------------

class CancelOrderRequest(BaseModel):
    user_id: int


@app.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    request: CancelOrderRequest,
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == request.user_id
    ).with_for_update().first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found for this user"
        )

    if order.status == "cancelled":
        raise HTTPException(400, "Order is already cancelled")

    if order.status != "placed":
        raise HTTPException(
            400,
            "This order can no longer be cancelled"
        )

    order.status = "cancelled"

    db.commit()
    db.refresh(order)

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": order.status
    }


# ---------------- USER ORDER HISTORY ----------------

@app.get("/orders/user/{user_id}")
def get_user_orders(
    user_id: int,
    db: Session = Depends(get_db)
):
    orders = db.query(Order).filter(
        Order.user_id == user_id
    ).order_by(
        Order.created_at.desc()
    ).all()

    result = []

    for order in orders:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == order.restaurant_id
        ).first()

        order_items = db.query(OrderItem).filter(
            OrderItem.order_id == order.id
        ).all()

        items = []

        for order_item in order_items:
            dish = db.query(Dish).filter(
                Dish.id == order_item.dish_id
            ).first()

            items.append({
                "dish_id": order_item.dish_id,
                "name": dish.name if dish else "Unknown dish",
                "quantity": order_item.quantity,
                "price": order_item.price,
                "subtotal": order_item.quantity * order_item.price
            })

        result.append({
            "order_id": order.id,
            "restaurant": restaurant.name if restaurant else "Unknown restaurant",
            "restaurant_id": order.restaurant_id,
            "items": items,
            "total_amount": order.total_amount,
            "status": order.status,
            "delivery_address": order.delivery_address,
            "eta_minutes": order.eta_minutes,
            "created_at": order.created_at.isoformat() if order.created_at else None
        })

    return {
        "user_id": user_id,
        "total_orders": len(result),
        "orders": result
    }
