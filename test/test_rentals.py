from sqlalchemy import text

from src.db import engine


def execute(sql, params=None):
    with engine.begin() as conn:
        conn.execute(text(sql), params or {})


def scalar(sql):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()


def create_data(balance=100):
    execute(
        "insert into tariffs (tariff_name, unlock_fee, price_per_minute, is_active) values ('Стандарт', 15.00, 4.50, true), ('Старий', 15.00, 4.00, false)"
    )
    execute(
        "insert into parking_zones (address, capacity) values ('вул. Перша, 1', 5), ('вул. Друга, 2', 1)"
    )
    execute(
        "insert into scooters (parking_zone_id, serial_number, battery_level, scooter_status) values (1, 'SR-0001', 90, 'available'), (1, 'SR-0002', 80, 'maintenance'), (2, 'SR-0003', 70, 'available')"
    )
    execute(
        "insert into users (first_name, last_name, email, phone) values ('Олена', 'Коваленко', 'olena@example.com', '+380501110001')"
    )
    execute(
        "insert into wallets (user_id, balance) values (1, :balance)",
        {"balance": balance},
    )


def start(client, scooter_id=1, tariff_id=1):
    return client.post(
        "/rentals",
        json={"user_id": 1, "scooter_id": scooter_id, "tariff_id": tariff_id},
    )


def test_start_rental_creates_rental_and_takes_scooter(client):
    create_data()

    response = start(client)

    assert response.status_code == 201
    assert response.json()["start_zone_id"] == 1
    assert scalar("select count(*) from rentals where end_time is null") == 1
    assert (
        scalar("select scooter_status from scooters where scooter_id = 1") == "rented"
    )
    assert scalar("select parking_zone_id from scooters where scooter_id = 1") is None


def test_start_rental_with_unknown_scooter_returns_404(client):
    create_data()

    response = start(client, scooter_id=99)

    assert response.status_code == 404


def test_start_rental_on_scooter_in_maintenance_returns_409(client):
    create_data()

    response = start(client, scooter_id=2)

    assert response.status_code == 409
    assert response.json()["detail"] == "Самокат недоступний"


def test_start_second_active_rental_returns_409(client):
    create_data()
    start(client, scooter_id=1)

    response = start(client, scooter_id=3)

    assert response.status_code == 409
    assert scalar("select count(*) from rentals") == 1


def test_start_rental_with_inactive_tariff_returns_409(client):
    create_data()

    response = start(client, tariff_id=2)

    assert response.status_code == 409


def test_start_rental_with_low_balance_changes_nothing(client):
    create_data(balance=5)

    response = start(client)

    assert response.status_code == 409
    assert response.json()["detail"] == "Недостатньо коштів для початку поїздки"
    assert scalar("select count(*) from rentals") == 0
    assert (
        scalar("select scooter_status from scooters where scooter_id = 1")
        == "available"
    )


def test_start_rental_for_deleted_user_returns_409(client):
    create_data()
    execute("update users set deleted_at = now() where user_id = 1")

    response = start(client)

    assert response.status_code == 409


def test_finish_rental_charges_wallet_and_returns_scooter(client):
    create_data()
    rental_id = start(client).json()["rental_id"]

    response = client.post(f"/rentals/{rental_id}/finish", json={"end_zone_id": 1})

    assert response.status_code == 200
    body = response.json()
    assert body["minutes"] == 1
    assert body["cost"] == 19.5
    assert body["balance"] == 80.5
    assert (
        scalar(
            "select count(*) from payments where payment_type = 'rental_charge' and amount = 19.50"
        )
        == 1
    )
    assert scalar("select balance from wallets where user_id = 1") == 80.5
    assert (
        scalar("select scooter_status from scooters where scooter_id = 1")
        == "available"
    )
    assert scalar("select parking_zone_id from scooters where scooter_id = 1") == 1


def test_finish_rental_twice_returns_409(client):
    create_data()
    rental_id = start(client).json()["rental_id"]
    client.post(f"/rentals/{rental_id}/finish", json={"end_zone_id": 1})

    response = client.post(f"/rentals/{rental_id}/finish", json={"end_zone_id": 1})

    assert response.status_code == 409
    assert scalar("select count(*) from payments") == 1


def test_finish_rental_in_full_zone_changes_nothing(client):
    create_data()
    rental_id = start(client).json()["rental_id"]

    response = client.post(f"/rentals/{rental_id}/finish", json={"end_zone_id": 2})

    assert response.status_code == 409
    assert response.json()["detail"] == "Паркувальна зона заповнена"
    assert scalar("select count(*) from rentals where end_time is null") == 1
    assert scalar("select count(*) from payments") == 0
    assert scalar("select balance from wallets where user_id = 1") == 100


def test_finish_unknown_rental_returns_404(client):
    response = client.post("/rentals/99/finish", json={"end_zone_id": 1})

    assert response.status_code == 404


def test_find_user_rentals_returns_rides_in_period(client):
    create_data()
    execute("""
        insert into rentals (user_id, scooter_id, tariff_id, start_zone_id, end_zone_id, start_time, end_time) values
          (1, 1, 1, 1, 1, '2026-10-05 10:00', '2026-10-05 10:20'),
          (1, 1, 1, 1, 1, '2026-11-05 10:00', '2026-11-05 10:20'),
          (1, 3, 1, 2, 1, '2026-11-20 10:00', '2026-11-20 10:20')
    """)

    response = client.get(
        "/rentals",
        params={
            "user_id": 1,
            "date_from": "2026-11-01T00:00:00",
            "date_to": "2026-12-01T00:00:00",
        },
    )

    assert response.status_code == 200
    rides = response.json()
    assert [ride["rental_id"] for ride in rides] == [3, 2]
    assert rides[0]["serial_number"] == "SR-0003"


def test_user_rating_orders_users_by_rides(client):
    create_data()
    execute(
        "insert into users (first_name, last_name, email, phone) values ('Андрій', 'Шевченко', 'andrii@example.com', '+380501110002'), ('Сергій', 'Шевчук', 'serhii@example.com', '+380501110003')"
    )
    execute("update users set deleted_at = now() where user_id = 3")
    execute("""
        insert into rentals (user_id, scooter_id, tariff_id, start_zone_id, end_zone_id, start_time, end_time) values
          (2, 1, 1, 1, 1, '2026-11-01 10:00', '2026-11-01 10:20'),
          (2, 1, 1, 1, 1, '2026-11-02 10:00', '2026-11-02 10:20'),
          (1, 3, 1, 2, 1, '2026-11-03 10:00', '2026-11-03 10:20')
    """)

    response = client.get("/rentals/rating")

    assert response.status_code == 200
    rating = response.json()
    assert [(row["last_name"], row["rides"], row["place"]) for row in rating] == [
        ("Шевченко", 2, 1),
        ("Коваленко", 1, 2),
    ]
