"""Schemas for the Inventory module."""

from pydantic import BaseModel


class ProductOut(BaseModel):
    code: str
    name: str
    price: int
    stock: int


class DeliveryCreated(BaseModel):
    id: int
