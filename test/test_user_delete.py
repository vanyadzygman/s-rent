from sqlalchemy import text

from src.db import engine


def execute(sql):
    with engine.begin() as conn:
        conn.execute(text(sql))


def scalar(sql):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()


def create_user_with_history():
    execute("insert into users (first_name, last_name, email, phone) values ('Олена', 'Коваленко', 'olena@example.com', '+380501110001')")
    execute("insert into wallets (user_id, balance) values (1, 100)")
    execute("insert into payments (wallet_id, payment_type, amount) values (1, 'top_up', 100)")


def start_active_rental():
    execute("insert into tariffs (tariff_name, unlock_fee, price_per_minute) values ('Стандарт', 15.00, 4.50)")
    execute("insert into parking_zones (address, capacity) values ('вул. Перша, 1', 5)")
    execute("insert into scooters (parking_zone_id, serial_number, battery_level, scooter_status) values (null, 'SR-0001', 90, 'rented')")
    execute("insert into rentals (user_id, scooter_id, tariff_id, start_zone_id) values (1, 1, 1, 1)")


def test_delete_user_marks_user_as_deleted_and_keeps_history(client):
    create_user_with_history()

    response = client.delete("/users/1")

    assert response.status_code == 204
    assert scalar("select count(*) from users where user_id = 1 and deleted_at is not null") == 1
    assert scalar("select count(*) from wallets where user_id = 1") == 1
    assert scalar("select count(*) from payments") == 1


def test_delete_user_twice_returns_409(client):
    create_user_with_history()
    client.delete("/users/1")

    response = client.delete("/users/1")

    assert response.status_code == 409
    assert response.json()["detail"] == "Користувача вже видалено"


def test_delete_unknown_user_returns_404(client):
    response = client.delete("/users/99")

    assert response.status_code == 404


def test_delete_user_with_active_rental_returns_409(client):
    create_user_with_history()
    start_active_rental()

    response = client.delete("/users/1")

    assert response.status_code == 409
    assert response.json()["detail"] == "У користувача є активна поїздка"
    assert scalar("select count(*) from users where deleted_at is null") == 1


def test_deleted_user_cannot_top_up(client):
    create_user_with_history()
    client.delete("/users/1")

    response = client.post("/users/1/top-up", json={"amount": 50})

    assert response.status_code == 409
    assert scalar("select balance from wallets where user_id = 1") == 100
