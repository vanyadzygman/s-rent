from sqlalchemy import text

from src.db import engine


def execute(sql):
    with engine.begin() as conn:
        conn.execute(text(sql))


def create_users():
    execute("""
        insert into users (first_name, last_name, email, phone) values
            ('Олена', 'Коваленко', 'olena@example.com', '+380501110001'),
            ('Максим', 'Бойко', 'maksym@example.com', '+380501110002'),
            ('Андрій', 'Шевченко', 'andrii@example.com', '+380501110003'),
            ('Сергій', 'Ковальчук', 'serhii@example.com', '+380501110004')
    """)
    execute("update users set deleted_at = now() where user_id = 4")


def create_payments():
    execute("insert into users (first_name, last_name, email, phone) values ('Олена', 'Коваленко', 'olena@example.com', '+380501110001'), ('Максим', 'Бойко', 'maksym@example.com', '+380501110002')")
    execute("insert into wallets (user_id) values (1), (2)")
    execute("""
        insert into payments (wallet_id, payment_type, amount, created_at) values
            (1, 'top_up', 100.00, '2026-09-15 10:00'),
            (1, 'top_up', 200.00, '2026-10-10 10:00'),
            (1, 'top_up', 300.00, '2026-11-20 10:00'),
            (2, 'top_up', 400.00, '2026-10-12 10:00')
    """)


def test_search_users_finds_by_part_of_last_name(client):
    create_users()

    response = client.get("/users", params={"search": "ко"})

    assert response.status_code == 200
    assert [user["last_name"] for user in response.json()] == ["Бойко", "Коваленко", "Шевченко"]


def test_search_users_ignores_letter_case(client):
    create_users()

    response = client.get("/users", params={"search": "КОВАЛ"})

    assert [user["last_name"] for user in response.json()] == ["Коваленко"]


def test_search_users_skips_deleted_users(client):
    create_users()

    response = client.get("/users", params={"search": "Ковальчук"})

    assert response.json() == []


def test_search_users_uses_pagination(client):
    create_users()

    response = client.get("/users", params={"search": "ко", "limit": 1, "offset": 1})

    assert [user["last_name"] for user in response.json()] == ["Коваленко"]


def test_find_payments_returns_user_payments_in_period(client):
    create_payments()

    response = client.get("/users/1/payments", params={"date_from": "2026-10-01T00:00:00", "date_to": "2026-12-01T00:00:00"})

    assert response.status_code == 200
    assert [payment["amount"] for payment in response.json()] == [300, 200]


def test_find_payments_uses_pagination(client):
    create_payments()

    response = client.get("/users/1/payments", params={"date_from": "2026-01-01T00:00:00", "date_to": "2027-01-01T00:00:00", "limit": 2, "offset": 1})

    assert [payment["amount"] for payment in response.json()] == [200, 100]
