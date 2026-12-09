from src.db import engine
from src.repositories import zone_repository


def zone_revenue(min_revenue):
    with engine.connect() as conn:
        rows = zone_repository.zone_revenue(conn, min_revenue)
    return [dict(row) for row in rows]
