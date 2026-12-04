"""Schemas for the Invoicing and Payment module."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class Receipt(BaseModel):
    reference: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    amount: int = Field(strict=True, gt=0, le=10**15)


class InvoiceOut(BaseModel):
    id: int
    delivery_id: int
    amount: int


class InvoiceCreated(BaseModel):
    id: int


class PaymentCreated(BaseModel):
    reference: str
