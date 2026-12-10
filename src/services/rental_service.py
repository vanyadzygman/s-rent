import math

from src.db import engine
from src.errors import ConflictError, NotFoundError
from src.repositories import rental_repository, scooter_repository


def calculate_cost(start_time, end_time, unlock_fee, price_per_minute):
    minutes = max(1, math.ceil((end_time - start_time).total_seconds() / 60))
    return minutes, unlock_fee + price_per_minute * minutes


def start_rental(user_id, scooter_id, tariff_id):
    with engine.begin() as conn:
        user = rental_repository.get_user(conn, user_id)
        if user is None:
            raise NotFoundError("Користувача не знайдено")
        if user["deleted_at"] is not None:
            raise ConflictError("Користувача видалено")

        tariff = rental_repository.get_tariff(conn, tariff_id)
        if tariff is None:
            raise NotFoundError("Тариф не знайдено")
        if not tariff["is_active"]:
            raise ConflictError("Тариф більше не діє")

        scooter = scooter_repository.get_scooter_for_update(conn, scooter_id)
        if scooter is None:
            raise NotFoundError("Самокат не знайдено")
        if scooter["scooter_status"] != "available":
            raise ConflictError("Самокат недоступний")

        if rental_repository.has_active_rental(conn, user_id):
            raise ConflictError("У користувача вже є активна поїздка")

        wallet = rental_repository.get_wallet_for_update(conn, user_id)
        if wallet["balance"] < tariff["unlock_fee"]:
            raise ConflictError("Недостатньо коштів для початку поїздки")

        rental = rental_repository.create_rental(
            conn,
            user_id,
            scooter_id,
            tariff_id,
            scooter["parking_zone_id"],
        )
        scooter_repository.set_rented(conn, scooter_id)

    return dict(rental)


def finish_rental(rental_id, end_zone_id):
    with engine.begin() as conn:
        rental = rental_repository.get_rental_for_update(conn, rental_id)
        if rental is None:
            raise NotFoundError("Поїздку не знайдено")
        if rental["end_time"] is not None:
            raise ConflictError("Поїздку вже завершено")

        zone = scooter_repository.get_zone_for_update(conn, end_zone_id)
        if zone is None:
            raise NotFoundError("Паркувальну зону не знайдено")
        if scooter_repository.count_in_zone(conn, end_zone_id) >= zone["capacity"]:
            raise ConflictError("Паркувальна зона заповнена")

        finished = rental_repository.finish_rental(
            conn,
            rental_id,
            end_zone_id,
        )
        tariff = rental_repository.get_tariff(conn, rental["tariff_id"])
        minutes, cost = calculate_cost(
            finished["start_time"],
            finished["end_time"],
            tariff["unlock_fee"],
            tariff["price_per_minute"],
        )

        wallet = rental_repository.get_wallet_for_update(
            conn,
            rental["user_id"],
        )
        balance = rental_repository.charge_wallet(
            conn,
            wallet["wallet_id"],
            rental_id,
            cost,
        )
        scooter_repository.set_available(
            conn,
            rental["scooter_id"],
            end_zone_id,
        )

    result = dict(finished)
    result["minutes"] = minutes
    result["cost"] = cost
    result["balance"] = balance
    return result


def find_user_rentals(user_id, date_from, date_to, limit, offset):
    with engine.connect() as conn:
        rows = rental_repository.find_user_rentals(
            conn,
            user_id,
            date_from,
            date_to,
            limit,
            offset,
        )
    return [dict(row) for row in rows]


def user_rating():
    with engine.connect() as conn:
        rows = rental_repository.user_rating(conn)
    return [dict(row) for row in rows]
