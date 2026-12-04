import os

from fastapi import HTTPException
from sqlalchemy import BigInteger, Column, ForeignKey, Integer, MetaData, String, Table, create_engine


engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg://erp:erp@localhost:5432/erp"))
meta = MetaData()
products = Table("product", meta, Column("code", String, primary_key=True),
                 Column("name", String, nullable=False), Column("price", Integer, nullable=False),
                 Column("stock", Integer, nullable=False))
orders = Table("sale_order", meta, Column("id", Integer, primary_key=True), Column("customer", String, nullable=False))
lines = Table("sale_line", meta, Column("order_id", ForeignKey("sale_order.id"), primary_key=True),
              Column("code", ForeignKey("product.code"), primary_key=True), Column("qty", Integer, nullable=False),
              Column("price", Integer, nullable=False))
deliveries = Table("delivery", meta, Column("id", Integer, primary_key=True),
                   Column("order_id", ForeignKey("sale_order.id"), unique=True, nullable=False))
shipped = Table("delivery_line", meta, Column("delivery_id", ForeignKey("delivery.id"), primary_key=True),
                Column("code", ForeignKey("product.code"), primary_key=True), Column("qty", Integer, nullable=False))
invoices = Table("invoice", meta, Column("id", Integer, primary_key=True),
                 Column("delivery_id", ForeignKey("delivery.id"), unique=True, nullable=False),
                 Column("amount", BigInteger, nullable=False))
payments = Table("payment", meta, Column("reference", String, primary_key=True),
                 Column("invoice_id", ForeignKey("invoice.id"), unique=True, nullable=False),
                 Column("amount", BigInteger, nullable=False))


def one(db, query, message):
    row = db.execute(query).mappings().first()
    if row is None:
        raise HTTPException(404, message)
    return dict(row)

