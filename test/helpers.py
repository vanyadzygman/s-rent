from sqlalchemy import text

from src.db import engine


def execute(sql, params=None):
    with engine.begin() as conn:
        conn.execute(text(sql), params or {})


def scalar(sql):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()
