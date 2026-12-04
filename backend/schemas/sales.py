"""Schemas for the Sales module."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from schemas.invoicing import InvoiceOut

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Line(BaseModel):
    code: Name
    qty: int = Field(strict=True, gt=0, le=100000)


class Sale(BaseModel):
    customer: Name
    items: list[Line] = Field(min_length=1, max_length=100)


class OrderOut(BaseModel):
    id: int
    customer: str


class OrderCreated(BaseModel):
    id: int


class OrderItemOut(BaseModel):
    order_id: int
    code: str
    qty: int
    price: int


class OrderDetail(BaseModel):
    id: int
    customer: str
    items: list[OrderItemOut]
    total: int
    delivery: int | None
    invoice: InvoiceOut | None
    payment: str | None
