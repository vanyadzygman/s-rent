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

---

## Запит 4: Вільні самокати в зоні (простий)

**Автор:** Кирило

**Бізнес-питання:** які самокати зараз доступні для оренди у вибраній паркувальній зоні?

**SQL-запит:**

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
order by s.battery_level desc,s.scooter_id
limit :limit offset :offset;
```

**Пояснення:**

- `parking_zone_id = :parking_zone_id` залишає самокати лише з вибраної зони.
- `scooter_status = 'available'` відкидає самокати в оренді, на обслуговуванні або списані.
- `join parking_zones` потрібен, щоб повернути адресу зони разом із самокатом.
- Спочатку показуються самокати з більшим зарядом батареї. `limit` і `offset` дають змогу переглядати результат сторінками.
- Індекс `scooters_zone_idx` прискорює пошук за `parking_zone_id`.

**Приклад виводу** (`:parking_zone_id = 4`, `:limit = 10`, `:offset = 0`):

| scooter_id | serial_number | battery_level | address |
|---:|---|---:|---|
| 4 | SR-0004 | 87 | Поштова площа, 2 |
| 8 | SR-0008 | 73 | Поштова площа, 2 |

---

## Запит 5: Історія поїздок користувача (простий)

**Автор:** Кирило

**Бізнес-питання:** які поїздки здійснив користувач за вибраний період і скільки коштувала кожна завершена поїздка?

**SQL-запит:**

```sql
select
  r.rental_id,
  r.start_time,
  r.end_time,
  r.start_zone_id,
  r.end_zone_id,
  s.serial_number,
  p.amount as charge
from rentals r
join scooters s on s.scooter_id = r.scooter_id
left join payments p
  on p.rental_id = r.rental_id
  and p.payment_type = 'rental_charge'
where r.user_id = :user_id
  and r.start_time >= :date_from
  and r.start_time < :date_to
order by r.start_time desc
limit :limit offset :offset;
```

**Пояснення:**

- `rentals` зберігає користувача, час і зони поїздки, а `scooters` додає серійний номер самоката.
- Період фільтрується за часом початку поїздки: від `:date_from` включно до `:date_to` не включно.
- `left join payments` залишає у видачі активні поїздки, для яких списання ще не створене. Для них `end_time`, `end_zone_id` і `charge` будуть порожніми.
- Індекс `rentals_user_start_idx (user_id, start_time)` підходить для пошуку історії одного користувача за періодом.

**Приклад виводу** (`:user_id = 1`, `:date_from = '2026-11-01'`, `:date_to = '2026-12-01'`, `:limit = 10`, `:offset = 0`):

| rental_id | start_time | end_time | start_zone_id | end_zone_id | serial_number | charge |
|---:|---|---|---:|---:|---|---:|
| 27 | 2026-11-29 18:00:00+00 | 2026-11-29 18:36:00+00 | 1 | 2 | SR-0002 | 177.00 |
| 26 | 2026-11-27 06:00:00+00 | 2026-11-27 06:23:00+00 | 3 | 3 | SR-0009 | 118.50 |
| 18 | 2026-11-07 06:00:00+00 | 2026-11-07 06:39:00+00 | 1 | 3 | SR-0005 | 190.50 |
| 16 | 2026-11-02 06:00:00+00 | 2026-11-02 06:13:00+00 | 1 | 1 | SR-0009 | 73.50 |

---

## Запит 6: Рейтинг користувачів за кількістю поїздок (аналітичний)

**Автор:** Кирило

**Бізнес-питання:** хто з активних користувачів здійснив найбільше поїздок?

**SQL-запит:**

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
  group by u.user_id,u.first_name,u.last_name
)
select
  user_id,
  first_name,
  last_name,
  rides,
  dense_rank() over (order by rides desc) as rank
from user_rides
order by rank,last_name,first_name
limit :limit offset :offset;
```

**Пояснення:**

- `left join` залишає в рейтингу й активних користувачів без поїздок: для них кількість дорівнює нулю.
- `deleted_at is null` виключає деактивовані акаунти.
- CTE `user_rides` підраховує поїздки кожного користувача. Активні поїздки теж рахуються: вони вже є записами в `rentals`.
- `dense_rank()` присвоює однакове місце користувачам з однаковою кількістю поїздок; наступне місце не пропускається. Наприклад, після двох користувачів на першому місці йдуть користувачі на другому.
- Сортування за прізвищем та ім'ям стабільно впорядковує користувачів з однаковим рейтингом. `limit` і `offset` застосовують пагінацію після ранжування.

**Приклад виводу** (`:limit = 10`, `:offset = 0`):

| user_id | first_name | last_name | rides | rank |
|---:|---|---|---:|---:|
| 1 | Олена | Коваленко | 8 | 1 |
| 2 | Андрій | Шевченко | 8 | 1 |
| 3 | Марія | Бондаренко | 6 | 2 |
| 4 | Дмитро | Ткаченко | 4 | 3 |
| 5 | Ірина | Кравченко | 3 | 4 |
| 6 | Олександр | Мельник | 1 | 5 |
| 7 | Наталія | Олійник | 1 | 5 |
| 10 | Максим | Бойко | 0 | 6 |
| 9 | Юлія | Поліщук | 0 | 6 |

У рейтингу Сергія Шевчука немає, бо його акаунт м'яко видалений. Активні поїздки (по одній у Коваленко й Ткаченка) враховані у підрахунку.
