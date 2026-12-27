from sqlalchemy import inspect, text
from database import engine, Base
import models


inspector = inspect(engine)

existing_tables = [
    table.name
    for table in Base.metadata.sorted_tables
    if inspector.has_table(table.name)
]

# Prevent accidental deletion of existing data
with engine.connect() as connection:
    for table_name in existing_tables:
        count = connection.execute(
            text(f'SELECT COUNT(*) FROM "{table_name}"')
        ).scalar()

        if count > 0:
            raise RuntimeError(
                f"Cannot reset: {table_name} contains {count} records."
            )

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

print("Tables recreated successfully!")