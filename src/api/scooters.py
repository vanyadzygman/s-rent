from fastapi import APIRouter, Query

from src.services import scooter_service

router = APIRouter(prefix="/scooters", tags=["scooters"])


@router.get("/available")
def find_available(
    parking_zone_id: int,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return scooter_service.find_available(
        parking_zone_id,
        limit,
        offset,
    )


@router.delete("/{scooter_id}", status_code=204)
def delete_scooter(scooter_id: int):
    scooter_service.delete_scooter(scooter_id)
