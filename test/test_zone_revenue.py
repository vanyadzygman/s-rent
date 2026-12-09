from sqlalchemy import text

from src.db import engine


def execute(sql):
    with engine.begin() as conn:
        conn.execute(text(sql))


def create_rides():
    execute("insert into tariffs (tariff_name, unlock_fee, price_per_minute) values ('Стандарт', 15.00, 4.50)")
    execute("insert into parking_zones (address, capacity) values ('вул. Перша, 1', 5), ('вул. Друга, 2', 5)")
    execute("insert into scooters (parking_zone_id, serial_number, battery_level, scooter_status) values (1, 'SR-0001', 90, 'available')")
    execute("insert into users (first_name, last_name, email, phone) values ('Олена', 'Коваленко', 'olena@example.com', '+380501110001')")
    execute("insert into wallets (user_id) values (1)")
    execute("""
        insert into rentals (user_id, scooter_id, tariff_id, start_zone_id, end_zone_id, start_time, end_time) values
            (1, 1, 1, 1, 1, '2026-10-05 10:00', '2026-10-05 10:20'),
            (1, 1, 1, 1, 2, '2026-10-20 10:00', '2026-10-20 10:10'),
            (1, 1, 1, 2, 1, '2026-10-07 10:00', '2026-10-07 10:05'),
            (1, 1, 1, 1, 1, '2026-11-03 10:00', '2026-11-03 10:15')
    """)
    execute("""
        insert into payments (wallet_id, rental_id, payment_type, amount) values
            (1, 1, 'rental_charge', 100.00),
            (1, 2, 'rental_charge', 50.00),
            (1, 3, 'rental_charge', 30.00),
            (1, 4, 'rental_charge', 80.00),
            (1, null, 'top_up', 500.00)
    """)


def test_zone_revenue_groups_by_zone_and_month(client):
    create_rides()

    response = client.get("/zones/revenue")

    assert response.status_code == 200
    assert [(row["address"], row["month"], row["rides"], row["revenue"]) for row in response.json()] == [
        ("вул. Перша, 1", "2026-10", 2, 150),
        ("вул. Друга, 2", "2026-10", 1, 30),
        ("вул. Перша, 1", "2026-11", 1, 80),
    ]


def test_zone_revenue_skips_groups_below_min_revenue(client):
    create_rides()

    response = client.get("/zones/revenue", params={"min_revenue": 60})

    assert [(row["address"], row["month"]) for row in response.json()] == [
        ("вул. Перша, 1", "2026-10"),
        ("вул. Перша, 1", "2026-11"),
    ]
