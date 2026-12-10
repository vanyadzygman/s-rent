from sqlalchemy import func, insert, select, text, update

from src.tables import payments, rentals, scooters, tariffs, users, wallets


USER_RATING = text("""
with user_rides as (
  select
    u.user_id,
    u.first_name,
    u.last_name,
    count(r.rental_id) as rides
  from users u
  left join rentals r on r.user_id = u.user_id
  where u.deleted_at is null
  group by u.user_id,u.first_name,u.last_name
)
select
  user_id,
  first_name,
  last_name,
  rides,
  dense_rank() over (order by rides desc) as place
from user_rides
order by place,last_name,first_name
""")


def get_user(conn, user_id):
    query = select(users.c.user_id, users.c.deleted_at).where(
        users.c.user_id == user_id
    )
    return conn.execute(query).mappings().first()


def get_tariff(conn, tariff_id):
    query = select(tariffs).where(tariffs.c.tariff_id == tariff_id)
    return conn.execute(query).mappings().first()


def get_wallet_for_update(conn, user_id):
    query = select(wallets).where(wallets.c.user_id == user_id).with_for_update()
    return conn.execute(query).mappings().first()


def has_active_rental(conn, user_id):
    query = select(rentals.c.rental_id).where(
        rentals.c.user_id == user_id,
        rentals.c.end_time.is_(None),
    )
    return conn.execute(query).first() is not None


def create_rental(conn, user_id, scooter_id, tariff_id, start_zone_id):
    query = (
        insert(rentals)
        .values(
            user_id=user_id,
            scooter_id=scooter_id,
            tariff_id=tariff_id,
            start_zone_id=start_zone_id,
        )
        .returning(
            rentals.c.rental_id,
            rentals.c.user_id,
            rentals.c.scooter_id,
            rentals.c.tariff_id,
            rentals.c.start_zone_id,
            rentals.c.start_time,
        )
    )
    return conn.execute(query).mappings().one()


def get_rental_for_update(conn, rental_id):
    query = select(rentals).where(rentals.c.rental_id == rental_id).with_for_update()
    return conn.execute(query).mappings().first()


def finish_rental(conn, rental_id, end_zone_id):
    query = (
        update(rentals)
        .where(rentals.c.rental_id == rental_id)
        .values(end_time=func.now(), end_zone_id=end_zone_id)
        .returning(
            rentals.c.rental_id,
            rentals.c.start_time,
            rentals.c.end_time,
            rentals.c.end_zone_id,
        )
    )
    return conn.execute(query).mappings().one()


def charge_wallet(conn, wallet_id, rental_id, amount):
    balance_query = (
        update(wallets)
        .where(wallets.c.wallet_id == wallet_id)
        .values(balance=wallets.c.balance - amount)
        .returning(wallets.c.balance)
    )
    balance = conn.execute(balance_query).scalar_one()

    payment_query = insert(payments).values(
        wallet_id=wallet_id,
        rental_id=rental_id,
        payment_type="rental_charge",
        amount=amount,
    )
    conn.execute(payment_query)

    return balance


def find_user_rentals(conn, user_id, date_from, date_to, limit, offset):
    query = (
        select(
            rentals.c.rental_id,
            rentals.c.start_time,
            rentals.c.end_time,
            rentals.c.start_zone_id,
            rentals.c.end_zone_id,
            scooters.c.serial_number,
        )
        .join(
            scooters,
            scooters.c.scooter_id == rentals.c.scooter_id,
        )
        .where(
            rentals.c.user_id == user_id,
            rentals.c.start_time >= date_from,
            rentals.c.start_time < date_to,
        )
        .order_by(rentals.c.start_time.desc())
        .limit(limit)
        .offset(offset)
    )
    return conn.execute(query).mappings().all()


def user_rating(conn):
    return conn.execute(USER_RATING).mappings().all()
