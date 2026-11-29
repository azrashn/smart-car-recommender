"""M1 catalogue module: REST endpoints and query services for vehicles (T05)."""

from app.catalog.router import get_catalog_db, router
from app.catalog.service import get_vehicle_by_id, list_vehicles

__all__ = [
    "get_catalog_db",
    "get_vehicle_by_id",
    "list_vehicles",
    "router",
]
