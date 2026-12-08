from sqlalchemy import func, insert, select, update

from src.tables import payments, rentals, users, wallets


def email_exists(conn, email):
    query = select(users.c.user_id).where(users.c.email == email)
    return conn.execute(query).first() is not None


def create_user(conn, first_name, last_name, email, phone):
    query = (
        insert(users)
        .values(first_name=first_name, last_name=last_name, email=email, phone=phone)
        .returning(users)
    )
    return conn.execute(query).mappings().one()


def create_wallet(conn, user_id):
    query = insert(wallets).values(user_id=user_id).returning(wallets)
    return conn.execute(query).mappings().one()


def get_user(conn, user_id):
    query = select(users).where(users.c.user_id == user_id)
    return conn.execute(query).mappings().first()


def get_wallet_for_update(conn, user_id):
    query = select(wallets).where(wallets.c.user_id == user_id).with_for_update()
    return conn.execute(query).mappings().one()


def add_to_balance(conn, wallet_id, amount):
    query = (
        update(wallets)
        .where(wallets.c.wallet_id == wallet_id)
        .values(balance=wallets.c.balance + amount)
        .returning(wallets.c.balance)
    )
    return conn.execute(query).scalar_one()


def create_top_up(conn, wallet_id, amount):
    query = (
        insert(payments)
        .values(wallet_id=wallet_id, payment_type="top_up", amount=amount)
        .returning(payments)
    )
    return conn.execute(query).mappings().one()


def has_active_rental(conn, user_id):
    query = select(rentals.c.rental_id).where(
        rentals.c.user_id == user_id,
        rentals.c.end_time.is_(None),
    )
    return conn.execute(query).first() is not None


def soft_delete(conn, user_id):
    query = (
        update(users)
        .where(users.c.user_id == user_id)
        .values(deleted_at=func.now(), updated_at=func.now())
    )
    conn.execute(query)
