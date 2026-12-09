from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from src.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


class RegisterUserRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=64)
    last_name: str = Field(min_length=1, max_length=64)
    email: str = Field(max_length=255)
    phone: str = Field(max_length=16)


class TopUpRequest(BaseModel):
    amount: Decimal = Field(gt=0, le=100000, decimal_places=2)


@router.post("", status_code=201)
def register_user(data: RegisterUserRequest):
    return user_service.register_user(data.first_name, data.last_name, data.email, data.phone)


@router.post("/{user_id}/top-up")
def top_up_wallet(user_id: int, data: TopUpRequest):
    return user_service.top_up_wallet(user_id, data.amount)


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int):
    user_service.delete_user(user_id)


@router.get("")
def search_users(
    search: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return user_service.search_users(search, limit, offset)


@router.get("/{user_id}/payments")
def find_payments(
    user_id: int,
    date_from: datetime,
    date_to: datetime,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return user_service.find_payments(user_id, date_from, date_to, limit, offset)
