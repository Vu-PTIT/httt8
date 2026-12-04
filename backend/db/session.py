"""Database engine, seed initialization, and query helpers."""

import os

from fastapi import HTTPException
from sqlalchemy import create_engine, insert, select

from db.models import meta, products

engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg://erp:erp@localhost:5432/erp"))


def init_db() -> None:
    """Create missing tables and seed sample products if the catalog is empty."""
    meta.create_all(engine)
    with engine.begin() as db:
        if db.scalar(select(products.c.code).limit(1)) is None:
            db.execute(
                insert(products),
                [
                    {"code": "SP01", "name": "Sổ tay bìa vải", "price": 150000, "stock": 10},
                    {"code": "SP02", "name": "Bút máy ngòi mảnh", "price": 85000, "stock": 6},
                ],
            )


def one(db, query, message: str) -> dict:
    """Fetch one row as a dict or raise HTTP 404."""
    row = db.execute(query).mappings().first()
    if row is None:
        raise HTTPException(404, message)
    return dict(row)
