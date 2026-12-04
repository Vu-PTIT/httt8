"""FastAPI application entry point for Sổ hàng ERP."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from api import inventory_router, invoicing_router, sales_router
from db.session import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Sổ hàng ERP", lifespan=lifespan)


@app.exception_handler(IntegrityError)
async def duplicate(request, error):
    return JSONResponse(status_code=409, content={"detail": "Chứng từ hoặc mã tham chiếu đã tồn tại."})


app.include_router(sales_router)
app.include_router(inventory_router)
app.include_router(invoicing_router)
