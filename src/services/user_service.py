from src.db import engine
from src.errors import AppError, ConflictError, NotFoundError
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


def top_up_wallet(user_id, amount):
    with engine.begin() as conn:
        user = user_repository.get_user(conn, user_id)
        if user is None:
            raise NotFoundError("Користувача не знайдено")
        if user["deleted_at"] is not None:
            raise ConflictError("Користувача видалено")

        wallet = user_repository.get_wallet_for_update(conn, user_id)
        balance = user_repository.add_to_balance(conn, wallet["wallet_id"], amount)
        payment = user_repository.create_top_up(conn, wallet["wallet_id"], amount)

    return {"balance": balance, "payment": dict(payment)}


def delete_user(user_id):
    with engine.begin() as conn:
        user = user_repository.get_user(conn, user_id)
        if user is None:
            raise NotFoundError("Користувача не знайдено")
        if user["deleted_at"] is not None:
            raise ConflictError("Користувача вже видалено")
        if user_repository.has_active_rental(conn, user_id):
            raise ConflictError("У користувача є активна поїздка")

        user_repository.soft_delete(conn, user_id)


def search_users(search, limit, offset):
    with engine.connect() as conn:
        rows = user_repository.search_users(conn, f"%{search}%", limit, offset)
    return [dict(row) for row in rows]


def find_payments(user_id, date_from, date_to, limit, offset):
    with engine.connect() as conn:
        rows = user_repository.find_payments(conn, user_id, date_from, date_to, limit, offset)
    return [dict(row) for row in rows]
