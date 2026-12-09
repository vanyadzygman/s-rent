from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from sqlalchemy import text

from src.db import engine
from src.repositories import user_repository
from src.services import user_service


def execute(sql):
    with engine.begin() as conn:
        conn.execute(text(sql))


def scalar(sql):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()


def create_user():
    execute("insert into users (first_name, last_name, email, phone) values ('Олена', 'Коваленко', 'olena@example.com', '+380501110001')")
    execute("insert into wallets (user_id) values (1)")


def test_top_up_increases_balance_and_creates_payment(client):
    create_user()

    response = client.post("/users/1/top-up", json={"amount": 150})

    assert response.status_code == 200
    assert response.json()["balance"] == 150
    assert scalar("select balance from wallets where user_id = 1") == 150
    assert scalar("select count(*) from payments where payment_type = 'top_up' and amount = 150") == 1


def test_two_top_ups_add_up(client):
    create_user()

    client.post("/users/1/top-up", json={"amount": 100})
    response = client.post("/users/1/top-up", json={"amount": 50.5})

    assert response.json()["balance"] == 150.5
    assert scalar("select count(*) from payments") == 2


def test_top_up_unknown_user_returns_404(client):
    response = client.post("/users/99/top-up", json={"amount": 100})

    assert response.status_code == 404


def test_top_up_deleted_user_returns_409(client):
    create_user()
    execute("update users set deleted_at = now() where user_id = 1")

    response = client.post("/users/1/top-up", json={"amount": 100})

    assert response.status_code == 409
    assert scalar("select balance from wallets where user_id = 1") == 0
    assert scalar("select count(*) from payments") == 0


@pytest.mark.parametrize("amount", [0, -50])
def test_top_up_with_wrong_amount_returns_422(client, amount):
    create_user()

    response = client.post("/users/1/top-up", json={"amount": amount})

    assert response.status_code == 422


def test_top_up_rolls_back_when_payment_fails(monkeypatch):
    create_user()

    def broken_create_top_up(conn, wallet_id, amount):
        raise RuntimeError("Платіж не створено")

    monkeypatch.setattr(user_repository, "create_top_up", broken_create_top_up)

    with pytest.raises(RuntimeError):
        user_service.top_up_wallet(1, Decimal("100.00"))

    assert scalar("select balance from wallets where user_id = 1") == 0


def test_parallel_top_ups_do_not_lose_money():
    create_user()

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda _: user_service.top_up_wallet(1, Decimal("10.00")), range(5)))

    assert scalar("select balance from wallets where user_id = 1") == 50
    assert scalar("select count(*) from payments") == 5
