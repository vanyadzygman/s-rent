from src.db import engine
from src.errors import AppError, ConflictError
from src.repositories import user_repository


def validate_email(email):
    if "@" not in email or "." not in email.split("@")[-1]:
        raise AppError("Некоректний email")


def validate_phone(phone):
    digits = phone[1:]
    if not phone.startswith("+") or not digits.isdigit() or not 10 <= len(digits) <= 15:
        raise AppError("Телефон має бути у форматі +380XXXXXXXXX")


def register_user(first_name, last_name, email, phone):
    email = email.strip().lower()
    validate_email(email)
    validate_phone(phone)

    with engine.begin() as conn:
        if user_repository.email_exists(conn, email):
            raise ConflictError("Користувач з таким email уже існує")

        user = user_repository.create_user(conn, first_name, last_name, email, phone)
        wallet = user_repository.create_wallet(conn, user["user_id"])

    return {"user": dict(user), "wallet": dict(wallet)}
