# Запити S-Rent

Прості запити (1, 2, 4, 5) та аналітичні (3, 6). Параметри позначено як `:назва`: застосунок передає їх через SQLAlchemy окремо від тексту запиту, тому SQL-ін'єкція неможлива. Приклади виводу отримано на демо-даних з `migrations/003_seed.sql`.

---

## Запит 1: Пошук користувачів за прізвищем (простий)

**Бізнес-питання:** як знайти користувача за частиною прізвища?

```sql
select
  user_id,
  first_name,
  last_name,
  email,
  phone
from users
where deleted_at is null
  and last_name ilike :search
order by last_name, first_name
limit :limit offset :offset;
```

---

## Запит 2: Платежі користувача за період (простий)

**Бізнес-питання:** які поповнення й списання були в гаманці користувача за вибраний період?

```sql
select
  p.payment_id,
  p.payment_type,
  p.amount,
  p.rental_id,
  p.created_at
from payments p
join wallets w on w.wallet_id = p.wallet_id
where w.user_id = :user_id
  and p.created_at >= :date_from
  and p.created_at < :date_to
order by p.created_at desc
limit :limit offset :offset;
```

---

## Запит 3: Дохід паркувальних зон за місяцями (аналітичний)

**Бізнес-питання:** які паркувальні зони приносять найбільше доходу і як дохід змінюється від місяця до місяця?

```sql
select
  z.address,
  to_char(r.start_time,'YYYY-MM') as month,
  count(*) as rides,
  sum(p.amount) as revenue
from payments p
join rentals r on r.rental_id = p.rental_id
join parking_zones z on z.parking_zone_id = r.start_zone_id
where p.payment_type = 'rental_charge'
group by z.address, month
having sum(p.amount) >= :min_revenue
order by month, revenue desc;
```

**Пояснення:**

- Три таблиці: платіж → поїздка → зона, з якої поїздка почалась.
- `where` лишає тільки списання за поїздки, без поповнень.
- `group by` зоною й місяцем: `count(*)` — кількість поїздок, `sum(p.amount)` — дохід.
- `having` відкидає групи з доходом менше `:min_revenue`. На відміну від `where`, він фільтрує вже після групування.

**Приклад виводу** (`:min_revenue = 150`):

| address              | month   | rides | revenue |
| -------------------- | ------- | ----: | ------: |
| вул. Хрещатик, 22    | 2026-09 |     3 |  461.00 |
| Контрактова площа, 4 | 2026-09 |     2 |  277.00 |
| вул. Хрещатик, 22    | 2026-10 |     4 |  738.00 |
| вул. Антоновича, 50  | 2026-10 |     2 |  230.50 |
| Поштова площа, 2     | 2026-10 |     2 |  206.00 |
| вул. Хрещатик, 22    | 2026-11 |     6 |  971.00 |
| Контрактова площа, 4 | 2026-11 |     2 |  212.00 |
| Поштова площа, 2     | 2026-11 |     2 |  192.00 |
| вул. Антоновича, 50  | 2026-11 |     2 |  183.00 |
| вул. Хрещатик, 22    | 2026-12 |     2 |  273.00 |

---

## Запит 4: Вільні самокати в зоні (простий)

**Бізнес-питання:** які самокати зараз можна взяти у вибраній паркувальній зоні?

```sql
select
  s.scooter_id,
  s.serial_number,
  s.battery_level,
  z.address
from scooters s
join parking_zones z on z.parking_zone_id = s.parking_zone_id
where s.parking_zone_id = :parking_zone_id
  and s.scooter_status = 'available'
order by s.battery_level desc, s.scooter_id
limit :limit offset :offset;
```

---

## Запит 5: Історія поїздок користувача (простий)

**Бізнес-питання:** які поїздки здійснив користувач за вибраний період?

```sql
select
  r.rental_id,
  r.start_time,
  r.end_time,
  r.start_zone_id,
  r.end_zone_id,
  s.serial_number
from rentals r
join scooters s on s.scooter_id = r.scooter_id
where r.user_id = :user_id
  and r.start_time >= :date_from
  and r.start_time < :date_to
order by r.start_time desc
limit :limit offset :offset;
```

---

## Запит 6: Рейтинг користувачів за кількістю поїздок (аналітичний)

**Бізнес-питання:** хто з активних користувачів здійснив найбільше поїздок?

```sql
with user_rides as (
  select
    u.user_id,
    u.first_name,
    u.last_name,
    count(r.rental_id) as rides
  from users u
  left join rentals r on r.user_id = u.user_id
  where u.deleted_at is null
  group by u.user_id, u.first_name, u.last_name
)
select
  user_id,
  first_name,
  last_name,
  rides,
  dense_rank() over (order by rides desc) as place
from user_rides
order by place, last_name, first_name;
```

**Пояснення:**

- CTE `user_rides` рахує поїздки кожного активного користувача. `left join` залишає й тих, хто ще не їздив: у них 0.
- `dense_rank()` — віконна функція: однакова кількість поїздок дає однакове місце, і наступне місце не пропускається.
- Видалені користувачі (`deleted_at` заповнений) у рейтинг не потрапляють.

**Приклад виводу:**

| user_id | first_name | last_name  | rides | place |
| ------: | ---------- | ---------- | ----: | ----: |
|       1 | Олена      | Коваленко  |     8 |     1 |
|       2 | Андрій     | Шевченко   |     8 |     1 |
|       3 | Марія      | Бондаренко |     6 |     2 |
|       4 | Дмитро     | Ткаченко   |     4 |     3 |
|       5 | Ірина      | Кравченко  |     3 |     4 |
|       6 | Олександр  | Мельник    |     1 |     5 |
|       7 | Наталія    | Олійник    |     1 |     5 |
|      10 | Максим     | Бойко      |     0 |     6 |
|       9 | Юлія       | Поліщук    |     0 |     6 |
