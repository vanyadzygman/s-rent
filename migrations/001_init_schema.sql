begin;

create type wallet_status as enum ('active','blocked');
create type zone_status as enum ('active','inactive');
create type scooter_status as enum ('available','rented','maintenance','decommissioned');
create type payment_type as enum ('top_up','rental_charge','refund');

create table users (
  user_id integer generated always as identity primary key,
  first_name varchar(64) not null,
  last_name varchar(64) not null,
  email varchar(255) not null,
  phone varchar(16) not null check (phone ~ '^\+[0-9]{10,15}$'),
  password_hash varchar(255) not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  deleted_at timestamptz
);

create table wallets (
  wallet_id integer generated always as identity primary key,
  user_id integer not null unique references users(user_id) on delete cascade,
  balance numeric(10,2) not null default 0,
  wallet_status wallet_status not null default 'active',
  version integer not null default 0
);

create table tariffs (
  tariff_id integer generated always as identity primary key,
  tariff_name varchar(50) not null unique,
  unlock_fee numeric(8,2) not null check (unlock_fee >= 0),
  price_per_minute numeric(8,2) not null check (price_per_minute > 0),
  is_active boolean not null default true
);

create table parking_zones (
  parking_zone_id integer generated always as identity primary key,
  address varchar(255) not null unique,
  capacity integer not null check (capacity > 0),
  zone_status zone_status not null default 'active'
);

create table scooters (
  scooter_id integer generated always as identity primary key,
  parking_zone_id integer references parking_zones(parking_zone_id) on delete restrict,
  serial_number varchar(32) not null unique,
  battery_level smallint not null check (battery_level between 0 and 100),
  scooter_status scooter_status not null,
  constraint scooters_zone_by_status_chk check (
    (scooter_status <> 'available' or parking_zone_id is not null)
    and (scooter_status <> 'rented' or parking_zone_id is null)
  )
);

create table rentals (
  rental_id integer generated always as identity primary key,
  user_id integer not null references users(user_id) on delete restrict,
  scooter_id integer not null references scooters(scooter_id) on delete restrict,
  tariff_id integer not null references tariffs(tariff_id) on delete restrict,
  start_zone_id integer not null references parking_zones(parking_zone_id) on delete restrict,
  end_zone_id integer references parking_zones(parking_zone_id) on delete restrict,
  start_time timestamptz not null default now(),
  end_time timestamptz,
  distance_km numeric(6,2) check (distance_km >= 0),
  constraint rentals_end_after_start_chk check (end_time > start_time),
  constraint rentals_finish_fields_chk check (
    (end_time is null and end_zone_id is null and distance_km is null)
    or (end_time is not null and end_zone_id is not null and distance_km is not null)
  )
);

create table payments (
  payment_id integer generated always as identity primary key,
  wallet_id integer not null references wallets(wallet_id) on delete restrict,
  rental_id integer references rentals(rental_id) on delete restrict,
  payment_type payment_type not null,
  amount numeric(10,2) not null check (amount > 0),
  created_at timestamptz not null default now(),
  constraint payments_rental_by_type_chk check (
    (payment_type = 'top_up' and rental_id is null)
    or (payment_type in ('rental_charge','refund') and rental_id is not null)
  )
);

commit;
