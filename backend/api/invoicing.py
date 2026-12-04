"""API endpoints for the Invoicing and Payment module (Hóa đơn và thu tiền)."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import BigInteger, insert, select

from db import session as db_session
from db.models import deliveries, invoices, lines, orders, payments, shipped
from db.session import one
from schemas.invoicing import InvoiceCreated, PaymentCreated, Receipt

router = APIRouter(tags=["Hóa đơn và thu tiền"])


@router.post("/api/orders/{oid}/invoice", status_code=201, response_model=InvoiceCreated)
def invoice_order(oid: int):
    """Create an invoice from an order's delivery quantities and locked order prices."""
    with db_session.engine.begin() as db:
        one(db, select(orders).where(orders.c.id == oid), "Không tìm thấy đơn.")
        did = db.scalar(select(deliveries.c.id).where(deliveries.c.order_id == oid))
        if did is None:
            raise HTTPException(409, "Cần xuất kho trước khi lập hóa đơn.")
        amounts = db.scalars(
            select(shipped.c.qty.cast(BigInteger) * lines.c.price)
            .join_from(shipped, lines, shipped.c.code == lines.c.code)
            .where(shipped.c.delivery_id == did, lines.c.order_id == oid)
        )
        iid = db.scalar(insert(invoices).values(delivery_id=did, amount=sum(amounts)).returning(invoices.c.id))
        return {"id": iid}


@router.post("/api/invoices/{iid}/payments", status_code=201, response_model=PaymentCreated)
def pay(iid: int, receipt: Receipt):
    """Confirm full payment for an invoice using a mock payment reference."""
    with db_session.engine.begin() as db:
        invoice = one(db, select(invoices).where(invoices.c.id == iid).with_for_update(), "Không tìm thấy hóa đơn.")
        if receipt.amount != invoice["amount"]:
            raise HTTPException(409, "Số tiền xác nhận phải bằng tổng hóa đơn.")
        db.execute(insert(payments).values(invoice_id=iid, **receipt.model_dump()))
        return {"reference": receipt.reference}
