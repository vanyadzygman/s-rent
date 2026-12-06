# Запити S-Rent

Тут зібрано SQL-запити проєкту: прості (вибірка з фільтрами, сортуванням і пагінацією) та аналітичні. Приклади виводу отримано на демо-даних з `migrations/003_seed.sql`.

Параметри позначено як `:назва`: так їх передає застосунок через SQLAlchemy (`text()`). Значення ніколи не вставляються в текст запиту, тому SQL-ін'єкція неможлива.

---

## Запит 1: Пошук користувачів (простий)

**Автор:** Іван

**Бізнес-питання:** як адміністратору знайти користувача за частиною імені, прізвища чи email?

**SQL-запит:**

```sql
select
  user_id,
  first_name,
  last_name,
  email,
  phone
from users
where deleted_at is null
  and (first_name ilike :search or last_name ilike :search or email ilike :search)
order by last_name,first_name
limit :limit offset :offset;
```

**Пояснення:**

- `ilike` шукає без урахування регістру, а `%` у шаблоні означає «будь-які символи». Шаблон `'%ко%'` знайде і «Коваленко», і «Бойко».
- `deleted_at is null` — м'яко видалені користувачі в пошук не потрапляють.
- `order by last_name,first_name` — сортування за алфавітом.
- `limit` / `offset` — пагінація: `limit` — скільки записів на сторінці, `offset` — скільки пропустити. Друга сторінка по 5 записів — це `offset 5`.
- Індекс тут не допомагає: шаблон з `%` на початку змушує переглянути всю таблицю. Для таблиці користувачів це прийнятно.

**Приклад виводу** (`:search = '%ко%'`, `:limit = 5`, `:offset = 0`):

| user_id | first_name | last_name | email | phone |
|---:|---|---|---|---|
| 10 | Максим | Бойко | maksym.boiko@example.com | +380501110010 |
| 3 | Марія | Бондаренко | mariia.bondarenko@example.com | +380501110003 |
| 1 | Олена | Коваленко | olena.kovalenko@example.com | +380501110001 |
| 5 | Ірина | Кравченко | iryna.kravchenko@example.com | +380501110005 |
| 4 | Дмитро | Ткаченко | dmytro.tkachenko@example.com | +380501110004 |

На другій сторінці (`:offset = 5`) — один запис: Андрій Шевченко. Видалений користувач Сергій Шевчук у пошук не потрапляє.

---

## Запит 2: Платежі користувача за період (простий)

**Автор:** Іван

**Бізнес-питання:** які поповнення й списання були в гаманці користувача за вибраний період?

**SQL-запит:**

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

**Пояснення:**

- `join wallets` — платежі прив'язані до гаманця, а шукаємо за користувачем.
- Період задано як «від включно — до не включно» (`>=` і `<`). Не треба думати про 23:59:59, а сусідні періоди не перетинаються.
- `order by p.created_at desc` — найновіші платежі зверху.
- Під цей запит створено індекс `payments_wallet_created_idx (wallet_id, created_at)`: він дає швидко знайти платежі одного гаманця в діапазоні дат.

**Приклад виводу** (`:user_id = 1`, `:date_from = '2026-10-01'`, `:date_to = '2026-12-01'`, `:limit = 10`, `:offset = 0`):

| payment_id | payment_type | amount | rental_id | created_at |
|---:|---|---:|---:|---|
| 44 | rental_charge | 177.00 | 27 | 2026-11-29 18:36:00+00 |
| 43 | rental_charge | 118.50 | 26 | 2026-11-27 06:23:00+00 |
| 35 | rental_charge | 190.50 | 18 | 2026-11-07 06:39:00+00 |
| 33 | rental_charge | 73.50 | 16 | 2026-11-02 06:13:00+00 |
| 9 | top_up | 700.00 | | 2026-10-31 20:00:00+00 |
| 26 | rental_charge | 183.00 | 9 | 2026-10-09 15:22:00+00 |

Поповнення не прив'язане до поїздки, тому `rental_id` у нього порожній.

---

## Запит 3: Дохід паркувальних зон за місяцями (аналітичний)

**Автор:** Іван

**Бізнес-питання:** які паркувальні зони приносять найбільше доходу і як дохід змінюється від місяця до місяця?

**SQL-запит:**

```sql
with zone_revenue as (
  select
    z.address,
    date_trunc('month',r.start_time) as month,
    count(*) as rides,
    sum(p.amount) as revenue
  from payments p
  join rentals r on r.rental_id = p.rental_id
  join parking_zones z on z.parking_zone_id = r.start_zone_id
  where p.payment_type = 'rental_charge'
  group by z.address,date_trunc('month',r.start_time)
  having sum(p.amount) >= :min_revenue
)
select
  address,
  to_char(month,'YYYY-MM') as month,
  rides,
  revenue,
  round(revenue / rides,2) as avg_check
from zone_revenue
order by month,revenue desc;
```

**Пояснення:**

- Три таблиці: `payments → rentals → parking_zones`. Списання прив'язане до поїздки, а поїздка — до зони, з якої почалась.
- `where p.payment_type = 'rental_charge'` — рахуємо лише списання за поїздки, без поповнень.
- `date_trunc('month', ...)` зводить час до початку місяця, щоб групувати по місяцях.
- `group by` зона й місяць: `count(*)` — кількість поїздок, `sum(p.amount)` — дохід.
- `having sum(p.amount) >= :min_revenue` відкидає групи з малим доходом. На відміну від `where`, `having` фільтрує вже після групування, тобто за значенням `sum`.
- CTE `with zone_revenue as (...)` — проміжний результат з ім'ям. Зовнішній запит лише форматує місяць і рахує середній чек (`revenue / rides`).
- `order by month,revenue desc` — по місяцях, а в кожному місяці найприбутковіші зони зверху.

**Приклад виводу** (`:min_revenue = 150`):

| address | month | rides | revenue | avg_check |
|---|---|---:|---:|---:|
| вул. Хрещатик, 22 | 2026-09 | 3 | 461.00 | 153.67 |
| Контрактова площа, 4 | 2026-09 | 2 | 277.00 | 138.50 |
| вул. Хрещатик, 22 | 2026-10 | 4 | 738.00 | 184.50 |
| вул. Антоновича, 50 | 2026-10 | 2 | 230.50 | 115.25 |
| Поштова площа, 2 | 2026-10 | 2 | 206.00 | 103.00 |
| вул. Хрещатик, 22 | 2026-11 | 6 | 971.00 | 161.83 |
| Контрактова площа, 4 | 2026-11 | 2 | 212.00 | 106.00 |
| Поштова площа, 2 | 2026-11 | 2 | 192.00 | 96.00 |
| вул. Антоновича, 50 | 2026-11 | 2 | 183.00 | 91.50 |
| вул. Хрещатик, 22 | 2026-12 | 2 | 273.00 | 136.50 |

**Висновки:** Хрещатик щомісяця дає найбільший дохід, і він зростає: 461 → 738 → 971 грн за вересень–листопад. Грудень неповний (лише перші дні). Три групи з доходом менше 150 грн відкинуто через `having`.
