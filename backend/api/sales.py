"""API endpoints for the Sales module (Bán hàng)."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import insert, select

from db import session as db_session
from db.models import deliveries, invoices, lines, orders, payments, products
from db.session import one
from schemas.sales import OrderCreated, OrderDetail, OrderOut, Sale

router = APIRouter(tags=["Bán hàng"])


@router.get("/api/orders", response_model=list[OrderOut])
def list_orders():
    """List sales orders sorted from newest to oldest."""
    with db_session.engine.connect() as db:
        return [dict(r) for r in db.execute(select(orders).order_by(orders.c.id.desc())).mappings()]


@router.post("/api/orders", status_code=201, response_model=OrderCreated)
def create_order(sale: Sale):
    """Create a sales order and lock item unit prices from the product catalog."""
    if len({i.code for i in sale.items}) != len(sale.items):
        raise HTTPException(422, "Mỗi sản phẩm chỉ xuất hiện một lần trong đơn.")
    with db_session.engine.begin() as db:
        oid = db.scalar(insert(orders).values(customer=sale.customer).returning(orders.c.id))
        for item in sale.items:
            product = one(db, select(products).where(products.c.code == item.code), "Không tìm thấy sản phẩm.")
            db.execute(insert(lines).values(order_id=oid, code=item.code, qty=item.qty, price=product["price"]))
        return {"id": oid}


@router.get("/api/orders/{oid}", response_model=OrderDetail)
def detail(oid: int):
    """Fetch order details along with linked delivery, invoice, and payment documents."""
    with db_session.engine.connect() as db:
        order = one(db, select(orders).where(orders.c.id == oid), "Không tìm thấy đơn.")
        items = db.execute(select(lines).where(lines.c.order_id == oid).order_by(lines.c.code)).mappings().all()
        delivery = db.scalar(select(deliveries.c.id).where(deliveries.c.order_id == oid))
        invoice = db.execute(select(invoices).where(invoices.c.delivery_id == delivery)).mappings().first()
        payment = db.scalar(select(payments.c.reference).where(payments.c.invoice_id == invoice["id"])) if invoice else None
        return {
            **order,
            "items": [dict(i) for i in items],
            "total": sum(i.qty * i.price for i in items),
            "delivery": delivery,
            "invoice": dict(invoice) if invoice else None,
            "payment": payment,
        }
