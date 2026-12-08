from sqlalchemy import Enum, column, table

scooter_status = Enum("available", "rented", "maintenance", "decommissioned", name="scooter_status")
payment_type = Enum("top_up", "rental_charge", name="payment_type")

users = table(
    "users",
    column("user_id"),
    column("first_name"),
    column("last_name"),
    column("email"),
    column("phone"),
    column("created_at"),
    column("updated_at"),
    column("deleted_at"),
)

wallets = table(
    "wallets",
    column("wallet_id"),
    column("user_id"),
    column("balance"),
)

tariffs = table(
    "tariffs",
    column("tariff_id"),
    column("tariff_name"),
    column("unlock_fee"),
    column("price_per_minute"),
    column("is_active"),
)

parking_zones = table(
    "parking_zones",
    column("parking_zone_id"),
    column("address"),
    column("capacity"),
)

scooters = table(
    "scooters",
    column("scooter_id"),
    column("parking_zone_id"),
    column("serial_number"),
    column("battery_level"),
    column("scooter_status", scooter_status),
)

rentals = table(
    "rentals",
    column("rental_id"),
    column("user_id"),
    column("scooter_id"),
    column("tariff_id"),
    column("start_zone_id"),
    column("end_zone_id"),
    column("start_time"),
    column("end_time"),
)

payments = table(
    "payments",
    column("payment_id"),
    column("wallet_id"),
    column("rental_id"),
    column("payment_type", payment_type),
    column("amount"),
    column("created_at"),
)
