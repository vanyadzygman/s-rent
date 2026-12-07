import os

ADMIN_DATABASE_URL = os.environ["DATABASE_URL"]
TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from src.db import engine
from src.main import app

MIGRATIONS_DIR = Path(__file__).parent.parent / "migrations"


@pytest.fixture(scope="session", autouse=True)
def test_database():
    admin_engine = create_engine(ADMIN_DATABASE_URL, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        conn.execute(text("drop database if exists srent_test with (force)"))
        conn.execute(text("create database srent_test"))
    admin_engine.dispose()

    migrations_engine = create_engine(TEST_DATABASE_URL, isolation_level="AUTOCOMMIT")
    with migrations_engine.connect() as conn:
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if "seed" not in path.name:
                conn.exec_driver_sql(path.read_text(encoding="utf-8"))
    migrations_engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables():
    with engine.begin() as conn:
        conn.execute(
            text(
                "truncate users, wallets, tariffs, parking_zones, scooters, rentals, payments restart identity cascade"
            )
        )


@pytest.fixture
def client():
    return TestClient(app)
