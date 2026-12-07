import json

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from src.db import engine
from src.errors import AppError, ConflictError, NotFoundError
from src.main import handle_app_error, handle_integrity_error


def test_app_error_returns_400():
    response = handle_app_error(None, AppError("Невірні дані"))

    assert response.status_code == 400
    assert json.loads(bytes(response.body)) == {"detail": "Невірні дані"}


def test_not_found_error_returns_404():
    response = handle_app_error(None, NotFoundError("Користувача не знайдено"))

    assert response.status_code == 404
    assert json.loads(bytes(response.body)) == {"detail": "Користувача не знайдено"}


def test_conflict_error_returns_409():
    response = handle_app_error(None, ConflictError("Самокат уже в поїздці"))

    assert response.status_code == 409
    assert json.loads(bytes(response.body)) == {"detail": "Самокат уже в поїздці"}


def test_integrity_error_returns_409_with_constraint_name():
    with pytest.raises(IntegrityError) as error, engine.begin() as conn:
        conn.execute(
            text(
                "insert into parking_zones (address, capacity) "
                "values ('вул. Тестова, 1', 0)"
            )
        )

    response = handle_integrity_error(None, error.value)

    assert response.status_code == 409
    assert (
        json.loads(bytes(response.body))["constraint"] == "parking_zones_capacity_check"
    )
