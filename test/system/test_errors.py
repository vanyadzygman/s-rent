import json

import pytest
from sqlalchemy.exc import IntegrityError

from src.errors import AppError, ConflictError, NotFoundError
from src.main import handle_app_error, handle_integrity_error

from helpers import execute


@pytest.mark.parametrize("error, status_code", [
    (AppError("Невірні дані"), 400),
    (NotFoundError("Користувача не знайдено"), 404),
    (ConflictError("Самокат уже в поїздці"), 409),
])
def test_app_error_returns_its_status_code(error, status_code):
    response = handle_app_error(None, error)

    assert response.status_code == status_code
    assert json.loads(response.body) == {"detail": str(error)}


def test_integrity_error_returns_409():
    with pytest.raises(IntegrityError) as error:
        execute("insert into parking_zones (address, capacity) values ('вул. Тестова, 1', 0)")

    response = handle_integrity_error(None, error.value)

    assert response.status_code == 409
    assert json.loads(response.body) == {"detail": "Дані суперечать обмеженням бази даних"}
