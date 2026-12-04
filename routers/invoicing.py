from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import BigInteger, insert, select

import database
from database import deliveries, invoices, lines, one, orders, payments, shipped

router = APIRouter(tags=["Hóa đơn và thu tiền"])


class Receipt(BaseModel):
    reference: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    amount: int = Field(strict=True, gt=0, le=10**15)


@router.post("/api/orders/{oid}/invoice", status_code=201)
def invoice_order(oid: int):
    with database.engine.begin() as db:
        one(db, select(orders).where(orders.c.id == oid), "Không tìm thấy đơn.")
        did = db.scalar(select(deliveries.c.id).where(deliveries.c.order_id == oid))
        if did is None:
            raise HTTPException(409, "Cần xuất kho trước khi lập hóa đơn.")
        amounts = db.scalars(select(shipped.c.qty.cast(BigInteger) * lines.c.price).join_from(shipped, lines, shipped.c.code == lines.c.code)
                             .where(shipped.c.delivery_id == did, lines.c.order_id == oid))
        iid = db.scalar(insert(invoices).values(delivery_id=did, amount=sum(amounts)).returning(invoices.c.id))
        return {"id": iid}


@router.post("/api/invoices/{iid}/payments", status_code=201)
def pay(iid: int, receipt: Receipt):
    with database.engine.begin() as db:
        invoice = one(db, select(invoices).where(invoices.c.id == iid).with_for_update(), "Không tìm thấy hóa đơn.")
        if receipt.amount != invoice["amount"]:
            raise HTTPException(409, "Số tiền xác nhận phải bằng tổng hóa đơn.")
        db.execute(insert(payments).values(invoice_id=iid, **receipt.model_dump()))
        return {"reference": receipt.reference}
