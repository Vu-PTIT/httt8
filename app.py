import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated
from sqlalchemy import (BigInteger, Column, ForeignKey, Integer, MetaData, String,
                        Table, create_engine, insert, select, update)
from sqlalchemy.exc import IntegrityError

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


@asynccontextmanager
async def lifespan(app):
    meta.create_all(engine)
    with engine.begin() as db:
        if db.scalar(select(products.c.code).limit(1)) is None:
            db.execute(insert(products), [
                dict(code="SP01", name="Sổ tay bìa vải", price=150000, stock=10),
                dict(code="SP02", name="Bút máy ngòi mảnh", price=85000, stock=6)])
    yield


app = FastAPI(title="Sổ hàng ERP", lifespan=lifespan)


@app.exception_handler(IntegrityError)
async def duplicate(request, error):
    return JSONResponse(status_code=409, content={"detail": "Chứng từ hoặc mã tham chiếu đã tồn tại."})


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Line(BaseModel):
    code: Name
    qty: int = Field(strict=True, gt=0, le=100000)


class Sale(BaseModel):
    customer: Name
    items: list[Line] = Field(min_length=1, max_length=100)


class Receipt(BaseModel):
    reference: Name
    amount: int = Field(strict=True, gt=0, le=10**15)


def one(db, query, message):
    row = db.execute(query).mappings().first()
    if row is None:
        raise HTTPException(404, message)
    return dict(row)


@app.get("/api/products")
def catalog():
    with engine.connect() as db:
        return [dict(r) for r in db.execute(select(products).order_by(products.c.code)).mappings()]


@app.get("/api/orders")
def list_orders():
    with engine.connect() as db:
        return [dict(r) for r in db.execute(select(orders).order_by(orders.c.id.desc())).mappings()]


@app.post("/api/orders", status_code=201)
def create_order(sale: Sale):
    if len({i.code for i in sale.items}) != len(sale.items):
        raise HTTPException(422, "Mỗi sản phẩm chỉ xuất hiện một lần trong đơn.")
    with engine.begin() as db:
        oid = db.scalar(insert(orders).values(customer=sale.customer).returning(orders.c.id))
        for item in sale.items:
            product = one(db, select(products).where(products.c.code == item.code), "Không tìm thấy sản phẩm.")
            db.execute(insert(lines).values(order_id=oid, code=item.code, qty=item.qty, price=product["price"]))
        return {"id": oid}


@app.get("/api/orders/{oid}")
def detail(oid: int):
    with engine.connect() as db:
        order = one(db, select(orders).where(orders.c.id == oid), "Không tìm thấy đơn.")
        items = db.execute(select(lines).where(lines.c.order_id == oid).order_by(lines.c.code)).mappings().all()
        delivery = db.scalar(select(deliveries.c.id).where(deliveries.c.order_id == oid))
        invoice = db.execute(select(invoices).where(invoices.c.delivery_id == delivery)).mappings().first()
        payment = db.scalar(select(payments.c.reference).where(payments.c.invoice_id == invoice["id"])) if invoice else None
        return {**order, "items": [dict(i) for i in items], "total": sum(i.qty*i.price for i in items),
                "delivery": delivery, "invoice": dict(invoice) if invoice else None, "payment": payment}


@app.post("/api/orders/{oid}/delivery", status_code=201)
def deliver(oid: int):
    with engine.begin() as db:
        one(db, select(orders).where(orders.c.id == oid).with_for_update(), "Không tìm thấy đơn.")
        did = db.scalar(insert(deliveries).values(order_id=oid).returning(deliveries.c.id))
        for item in db.execute(select(lines).where(lines.c.order_id == oid).order_by(lines.c.code)).mappings().all():
            changed = db.execute(update(products).where(products.c.code == item.code, products.c.stock >= item.qty)
                                 .values(stock=products.c.stock - item.qty))
            if changed.rowcount != 1:
                raise HTTPException(409, f"{item.code} không đủ tồn kho để xuất {item.qty} sản phẩm.")
            db.execute(insert(shipped).values(delivery_id=did, code=item.code, qty=item.qty))
        return {"id": did}


@app.post("/api/orders/{oid}/invoice", status_code=201)
def invoice_order(oid: int):
    with engine.begin() as db:
        one(db, select(orders).where(orders.c.id == oid), "Không tìm thấy đơn.")
        did = db.scalar(select(deliveries.c.id).where(deliveries.c.order_id == oid))
        if did is None:
            raise HTTPException(409, "Cần xuất kho trước khi lập hóa đơn.")
        amounts = db.scalars(select(shipped.c.qty.cast(BigInteger) * lines.c.price).join_from(shipped, lines, shipped.c.code == lines.c.code)
                             .where(shipped.c.delivery_id == did, lines.c.order_id == oid))
        iid = db.scalar(insert(invoices).values(delivery_id=did, amount=sum(amounts)).returning(invoices.c.id))
        return {"id": iid}


@app.post("/api/invoices/{iid}/payments", status_code=201)
def pay(iid: int, receipt: Receipt):
    with engine.begin() as db:
        invoice = one(db, select(invoices).where(invoices.c.id == iid).with_for_update(), "Không tìm thấy hóa đơn.")
        if receipt.amount != invoice["amount"]:
            raise HTTPException(409, "Số tiền xác nhận phải bằng tổng hóa đơn.")
        db.execute(insert(payments).values(invoice_id=iid, **receipt.model_dump()))
        return {"reference": receipt.reference}
