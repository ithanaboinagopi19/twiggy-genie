import json
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from database import engine
from models import Restaurant, Dish


SessionLocal = sessionmaker(bind=engine)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

RESTAURANTS_FILE = DATA_DIR / "restaurants.json"
DISHES_FILE = DATA_DIR / "dishes.json"


def load_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    db = SessionLocal()

    try:
        restaurants = load_json(RESTAURANTS_FILE)
        dishes = load_json(DISHES_FILE)

        if db.query(Restaurant).count() > 0:
            print("Database already seeded. Skipping duplicate insertion.")
            return

        restaurant_objects = [
            Restaurant(
                id=r["id"],
                name=r["name"],
                city=r["city"],
                cuisine=r["cuisine"],
                description=r["description"],
                lat=r["lat"],
                lng=r["lng"],
                rating=r["rating"],
                open_hours=r["open_hours"],
                is_open=r["is_open"],
                price_band=r["price_band"],
            )
            for r in restaurants
        ]

        db.add_all(restaurant_objects)
        db.flush()

        dish_objects = [
            Dish(
                id=d["id"],
                restaurant_id=d["restaurant_id"],
                name=d["name"],
                veg_type=d["veg_type"],
                jain_friendly=d["jain_friendly"],
                spice_level=d["spice_level"],
                allergens=d["allergens"],
                price=d["price"],
                prep_minutes=d["prep_minutes"],
                rating=d["rating"],
            )
            for d in dishes
        ]

        db.add_all(dish_objects)
        db.commit()

        print(f"Restaurants inserted: {len(restaurant_objects)}")
        print(f"Dishes inserted: {len(dish_objects)}")
        print("Dataset seeded successfully!")

    except Exception as error:
        db.rollback()
        print(f"Seeding failed: {error}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()