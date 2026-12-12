import pytest

from src.errors import AppError
from src.services.user_service import validate_email, validate_phone


def test_validate_phone_accepts_international_format():
    validate_phone("+380501110001")


@pytest.mark.parametrize("phone", ["380501110001", "+38050", "+38050111000a", "+3805011100011234"])
def test_validate_phone_rejects_wrong_format(phone):
    with pytest.raises(AppError):
        validate_phone(phone)


def test_validate_email_accepts_normal_email():
    validate_email("olena.kovalenko@example.com")


@pytest.mark.parametrize("email", ["olena.example.com", "olena@example", "olena@"])
def test_validate_email_rejects_wrong_format(email):
    with pytest.raises(AppError):
        validate_email(email)
