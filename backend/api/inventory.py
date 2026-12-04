"""API endpoints for the Inventory module (Kho)."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import insert, select, update

from db import session as db_session
from db.models import deliveries, lines, orders, products, shipped
from db.session import one
from schemas.inventory import DeliveryCreated, ProductOut

router = APIRouter(tags=["Kho"])


@router.get("/api/products", response_model=list[ProductOut])
def catalog():
    """Return all products with current prices and stock levels."""
    with db_session.engine.connect() as db:
        return [dict(r) for r in db.execute(select(products).order_by(products.c.code)).mappings()]


@router.post("/api/orders/{oid}/delivery", status_code=201, response_model=DeliveryCreated)
def deliver(oid: int):
    """Issue a delivery note for an order and deduct stock atomically."""
    with db_session.engine.begin() as db:
        one(db, select(orders).where(orders.c.id == oid).with_for_update(), "Không tìm thấy đơn.")
        did = db.scalar(insert(deliveries).values(order_id=oid).returning(deliveries.c.id))
        for item in db.execute(select(lines).where(lines.c.order_id == oid).order_by(lines.c.code)).mappings().all():
            changed = db.execute(
                update(products)
                .where(products.c.code == item.code, products.c.stock >= item.qty)
                .values(stock=products.c.stock - item.qty)
            )
            if changed.rowcount != 1:
                raise HTTPException(409, f"{item.code} không đủ tồn kho để xuất {item.qty} sản phẩm.")
            db.execute(insert(shipped).values(delivery_id=did, code=item.code, qty=item.qty))
        return {"id": did}
