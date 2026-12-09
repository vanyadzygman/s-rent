from decimal import Decimal

from fastapi import APIRouter, Query

from src.services import zone_service

router = APIRouter(prefix="/zones", tags=["zones"])


@router.get("/revenue")
def zone_revenue(min_revenue: Decimal = Query(default=Decimal("0"), ge=0)):
    return zone_service.zone_revenue(min_revenue)
