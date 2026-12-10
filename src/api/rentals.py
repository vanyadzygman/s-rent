from datetime import datetime

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from src.services import rental_service

router = APIRouter(prefix="/rentals", tags=["rentals"])


class StartRentalRequest(BaseModel):
    user_id: int = Field(gt=0)
    scooter_id: int = Field(gt=0)
    tariff_id: int = Field(gt=0)


class FinishRentalRequest(BaseModel):
    end_zone_id: int = Field(gt=0)


@router.post("", status_code=201)
def start_rental(data: StartRentalRequest):
    return rental_service.start_rental(
        data.user_id,
        data.scooter_id,
        data.tariff_id,
    )


@router.post("/{rental_id}/finish")
def finish_rental(
    rental_id: int,
    data: FinishRentalRequest,
):
    return rental_service.finish_rental(
        rental_id,
        data.end_zone_id,
    )


@router.get("")
def find_user_rentals(
    user_id: int,
    date_from: datetime,
    date_to: datetime,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return rental_service.find_user_rentals(
        user_id,
        date_from,
        date_to,
        limit,
        offset,
    )


@router.get("/rating")
def user_rating():
    return rental_service.user_rating()
