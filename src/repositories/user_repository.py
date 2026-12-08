from sqlalchemy import insert, select

from src.tables import users, wallets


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
