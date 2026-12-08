import pytest
from sqlalchemy import text

from src.db import engine
from src.repositories import user_repository
from src.services import user_service

NEW_USER = {
    "first_name": "Олена",
    "last_name": "Коваленко",
    "email": "olena.kovalenko@example.com",
    "phone": "+380501110001",
}


def count(sql):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()


def test_register_user_creates_user_and_wallet(client):
    response = client.post("/users", json=NEW_USER)

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["user_id"] == 1
    assert body["user"]["email"] == "olena.kovalenko@example.com"
    assert body["wallet"]["balance"] == 0
    assert count("select count(*) from users") == 1
    assert count("select count(*) from wallets where user_id = 1") == 1


def test_register_user_stores_email_in_lower_case(client):
    response = client.post("/users", json={**NEW_USER, "email": "  Olena.Kovalenko@Example.COM "})

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "olena.kovalenko@example.com"


def test_register_user_with_existing_email_returns_409(client):
    client.post("/users", json=NEW_USER)

    response = client.post("/users", json={**NEW_USER, "phone": "+380501110002"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Користувач з таким email уже існує"
    assert count("select count(*) from users") == 1


def test_register_user_with_invalid_phone_returns_400(client):
    response = client.post("/users", json={**NEW_USER, "phone": "380501110001"})

    assert response.status_code == 400
    assert count("select count(*) from users") == 0


def test_register_user_with_too_long_name_returns_422(client):
    response = client.post("/users", json={**NEW_USER, "first_name": "О" * 65})

    assert response.status_code == 422
    assert count("select count(*) from users") == 0


def test_register_user_rolls_back_when_wallet_creation_fails(monkeypatch):
    def broken_create_wallet(conn, user_id):
        raise RuntimeError("Гаманець не створено")

    monkeypatch.setattr(user_repository, "create_wallet", broken_create_wallet)

    with pytest.raises(RuntimeError):
        user_service.register_user("Олена", "Коваленко", "olena.kovalenko@example.com", "+380501110001")

    assert count("select count(*) from users") == 0
