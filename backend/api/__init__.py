"""API routers for the ERP business modules."""

from api.inventory import router as inventory_router
from api.invoicing import router as invoicing_router
from api.sales import router as sales_router

__all__ = ["inventory_router", "invoicing_router", "sales_router"]
