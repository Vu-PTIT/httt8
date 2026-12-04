from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError

import database
from database import meta, products
from routers import inventory, invoicing, sales


@asynccontextmanager
async def lifespan(app):
    meta.create_all(database.engine)
    with database.engine.begin() as db:
        if db.scalar(select(products.c.code).limit(1)) is None:
            db.execute(insert(products), [
                dict(code="SP01", name="Sổ tay bìa vải", price=150000, stock=10),
                dict(code="SP02", name="Bút máy ngòi mảnh", price=85000, stock=6)])
    yield


app = FastAPI(title="Sổ hàng ERP", lifespan=lifespan)


@app.exception_handler(IntegrityError)
async def duplicate(request, error):
    return JSONResponse(status_code=409, content={"detail": "Chứng từ hoặc mã tham chiếu đã tồn tại."})


app.include_router(sales.router)
app.include_router(inventory.router)
app.include_router(invoicing.router)
