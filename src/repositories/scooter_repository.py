from sqlalchemy import delete, func, select, update

from src.tables import parking_zones, rentals, scooters


def get_scooter_for_update(conn, scooter_id):
    query = (
        select(scooters).where(scooters.c.scooter_id == scooter_id).with_for_update()
    )
    return conn.execute(query).mappings().first()


def set_rented(conn, scooter_id):
    query = (
        update(scooters)
        .where(scooters.c.scooter_id == scooter_id)
        .values(scooter_status="rented", parking_zone_id=None)
    )
    conn.execute(query)


def set_available(conn, scooter_id, parking_zone_id):
    query = (
        update(scooters)
        .where(scooters.c.scooter_id == scooter_id)
        .values(
            scooter_status="available",
            parking_zone_id=parking_zone_id,
        )
    )
    conn.execute(query)


def get_zone_for_update(conn, parking_zone_id):
    query = (
        select(parking_zones)
        .where(parking_zones.c.parking_zone_id == parking_zone_id)
        .with_for_update()
    )
    return conn.execute(query).mappings().first()


def count_in_zone(conn, parking_zone_id):
    query = (
        select(func.count())
        .select_from(scooters)
        .where(scooters.c.parking_zone_id == parking_zone_id)
    )
    return conn.execute(query).scalar_one()


def has_rentals(conn, scooter_id):
    query = (
        select(rentals.c.rental_id).where(rentals.c.scooter_id == scooter_id).limit(1)
    )
    return conn.execute(query).first() is not None


def delete_scooter(conn, scooter_id):
    query = delete(scooters).where(scooters.c.scooter_id == scooter_id)
    conn.execute(query)


def find_available(conn, parking_zone_id, limit, offset):
    query = (
        select(
            scooters.c.scooter_id,
            scooters.c.serial_number,
            scooters.c.battery_level,
            parking_zones.c.address,
        )
        .join(
            parking_zones,
            parking_zones.c.parking_zone_id == scooters.c.parking_zone_id,
        )
        .where(
            scooters.c.parking_zone_id == parking_zone_id,
            scooters.c.scooter_status == "available",
        )
        .order_by(
            scooters.c.battery_level.desc(),
            scooters.c.scooter_id,
        )
        .limit(limit)
        .offset(offset)
    )
    return conn.execute(query).mappings().all()
