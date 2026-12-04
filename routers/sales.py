from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import insert, select

import database
from database import deliveries, invoices, lines, one, orders, payments, products

router = APIRouter(tags=["Bán hàng"])


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Line(BaseModel):
    code: Name
    qty: int = Field(strict=True, gt=0, le=100000)


class Sale(BaseModel):
    customer: Name
    items: list[Line] = Field(min_length=1, max_length=100)


@router.get("/api/orders")
def list_orders():
    with database.engine.connect() as db:
        return [dict(r) for r in db.execute(select(orders).order_by(orders.c.id.desc())).mappings()]


@router.post("/api/orders", status_code=201)
def create_order(sale: Sale):
    if len({i.code for i in sale.items}) != len(sale.items):
        raise HTTPException(422, "Mỗi sản phẩm chỉ xuất hiện một lần trong đơn.")
    with database.engine.begin() as db:
        oid = db.scalar(insert(orders).values(customer=sale.customer).returning(orders.c.id))
        for item in sale.items:
            product = one(db, select(products).where(products.c.code == item.code), "Không tìm thấy sản phẩm.")
            db.execute(insert(lines).values(order_id=oid, code=item.code, qty=item.qty, price=product["price"]))
        return {"id": oid}


@router.get("/api/orders/{oid}")
def detail(oid: int):
    with database.engine.connect() as db:
        order = one(db, select(orders).where(orders.c.id == oid), "Không tìm thấy đơn.")
        items = db.execute(select(lines).where(lines.c.order_id == oid).order_by(lines.c.code)).mappings().all()
        delivery = db.scalar(select(deliveries.c.id).where(deliveries.c.order_id == oid))
        invoice = db.execute(select(invoices).where(invoices.c.delivery_id == delivery)).mappings().first()
        payment = db.scalar(select(payments.c.reference).where(payments.c.invoice_id == invoice["id"])) if invoice else None
        return {**order, "items": [dict(i) for i in items], "total": sum(i.qty*i.price for i in items),
                "delivery": delivery, "invoice": dict(invoice) if invoice else None, "payment": payment}


