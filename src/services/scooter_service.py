from src.db import engine
from src.errors import ConflictError, NotFoundError
from src.repositories import scooter_repository


def delete_scooter(scooter_id):
    with engine.begin() as conn:
        scooter = scooter_repository.get_scooter_for_update(conn, scooter_id)
        if scooter is None:
            raise NotFoundError("Самокат не знайдено")
        if scooter_repository.has_rentals(conn, scooter_id):
            raise ConflictError("Самокат має історію поїздок, його можна лише списати")

        scooter_repository.delete_scooter(conn, scooter_id)


def find_available(parking_zone_id, limit, offset):
    with engine.connect() as conn:
        rows = scooter_repository.find_available(
            conn,
            parking_zone_id,
            limit,
            offset,
        )
    return [dict(row) for row in rows]
