begin;

create unique index users_email_active_uq on users(email) where deleted_at is null;

create unique index rentals_user_active_uq on rentals(user_id) where end_time is null;

create unique index rentals_scooter_active_uq on rentals(scooter_id) where end_time is null;

create index rentals_user_start_idx on rentals(user_id,start_time);

create index payments_wallet_created_idx on payments(wallet_id,created_at);

create index scooters_available_zone_idx on scooters(parking_zone_id) where scooter_status = 'available';

commit;
