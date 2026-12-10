from sqlalchemy import text

from src.db import engine


def execute(sql):
    with engine.begin() as conn:
        conn.execute(text(sql))


def scalar(sql):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()


def create_data():
    execute(
        "insert into tariffs (tariff_name, unlock_fee, price_per_minute) values ('Стандарт', 15.00, 4.50)"
    )
    execute(
        "insert into parking_zones (address, capacity) values ('вул. Перша, 1', 5), ('вул. Друга, 2', 5)"
    )
    execute(
        "insert into scooters (parking_zone_id, serial_number, battery_level, scooter_status) values (1, 'SR-0001', 60, 'available'), (1, 'SR-0002', 90, 'available'), (1, 'SR-0003', 80, 'maintenance'), (2, 'SR-0004', 70, 'available')"
    )
    execute(
        "insert into users (first_name, last_name, email, phone) values ('Олена', 'Коваленко', 'olena@example.com', '+380501110001')"
    )


def test_find_available_returns_only_free_scooters_in_zone(client):
    create_data()

    response = client.get("/scooters/available", params={"parking_zone_id": 1})

    assert response.status_code == 200
    assert [scooter["serial_number"] for scooter in response.json()] == [
        "SR-0002",
        "SR-0001",
    ]


def test_find_available_uses_pagination(client):
    create_data()

    response = client.get(
        "/scooters/available", params={"parking_zone_id": 1, "limit": 1, "offset": 1}
    )

    assert [scooter["serial_number"] for scooter in response.json()] == ["SR-0001"]


def test_delete_scooter_without_rentals(client):
    create_data()

    response = client.delete("/scooters/4")

    assert response.status_code == 204
    assert scalar("select count(*) from scooters where scooter_id = 4") == 0


def test_delete_scooter_with_rentals_returns_409(client):
    create_data()
    execute(
        "insert into rentals (user_id, scooter_id, tariff_id, start_zone_id, end_zone_id, start_time, end_time) values (1, 4, 1, 2, 2, '2026-11-01 10:00', '2026-11-01 10:20')"
    )

    response = client.delete("/scooters/4")

    assert response.status_code == 409
    assert scalar("select count(*) from scooters where scooter_id = 4") == 1


def test_delete_unknown_scooter_returns_404(client):
    response = client.delete("/scooters/99")

    assert response.status_code == 404
