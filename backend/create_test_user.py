from database import SessionLocal
from models import User

db = SessionLocal()

try:
    existing_user = db.query(User).filter(
        User.email == "demo@twiggy.com"
    ).first()

    if existing_user:
        print("Demo user already exists!")
        print("User ID:", existing_user.id)

    else:
        user = User(
            name="Demo User",
            email="demo@twiggy.com",
            password_hash="TEMPORARY_NOT_FOR_LOGIN",
            address="Hyderabad, Telangana",
            dietary_preference="veg",
            allergens="peanut",
            budget=1000
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        print("Demo user created successfully!")
        print("User ID:", user.id)

finally:
    db.close()