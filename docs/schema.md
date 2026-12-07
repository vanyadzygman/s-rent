# Схема бази даних S-Rent

Сервіс оренди електросамокатів. База даних зберігає користувачів і їхні гаманці, тарифи, паркувальні зони, самокати, поїздки та платежі: 7 таблиць у третій нормальній формі. Схему створюють міграції `migrations/001_init_schema.sql` і `migrations/002_indexes.sql`.

## ER-діаграма

```mermaid
erDiagram
  users ||--|| wallets : "має"
  users ||--o{ rentals : "здійснює"
  wallets ||--o{ payments : "має операції"
  rentals |o--o{ payments : "оплачується"
  tariffs ||--o{ rentals : "тарифікує"
  scooters ||--o{ rentals : "використовується"
  parking_zones |o--o{ scooters : "приймає"
  parking_zones ||--o{ rentals : "старт"
  parking_zones |o--o{ rentals : "фініш"

  users {
    int user_id PK
    string first_name
    string last_name
    string email
    string phone
    datetime created_at
    datetime updated_at
    datetime deleted_at
  }

  wallets {
    int wallet_id PK
    int user_id FK
    decimal balance
  }

  payments {
    int payment_id PK
    int wallet_id FK
    int rental_id FK
    enum payment_type
    decimal amount
    datetime created_at
  }

  tariffs {
    int tariff_id PK
    string tariff_name
    decimal unlock_fee
    decimal price_per_minute
    boolean is_active
  }

  parking_zones {
    int parking_zone_id PK
    string address
    int capacity
  }

  scooters {
    int scooter_id PK
    int parking_zone_id FK
    string serial_number
    int battery_level
    enum scooter_status
  }

  rentals {
    int rental_id PK
    int user_id FK
    int scooter_id FK
    int tariff_id FK
    int start_zone_id FK
    int end_zone_id FK
    datetime start_time
    datetime end_time
  }
```

## Таблиці

### Таблиця `users`

**Призначення:** користувачі сервісу. Видалення м'яке: заповнюється `deleted_at`, а рядок залишається.

| Стовпець   | Тип            | Обмеження                 | Опис                                                         |
| ---------- | -------------- | ------------------------- | ------------------------------------------------------------ |
| user_id    | `integer`      | PK, identity              | ідентифікатор користувача                                    |
| first_name | `varchar(64)`  | NOT NULL                  | ім'я                                                         |
| last_name  | `varchar(64)`  | NOT NULL                  | прізвище                                                     |
| email      | `varchar(255)` | NOT NULL, UNIQUE          | email; унікальний серед усіх користувачів, зокрема видалених |
| phone      | `varchar(16)`  | NOT NULL                  | телефон; формат перевіряє застосунок                         |
| created_at | `timestamptz`  | NOT NULL, DEFAULT `now()` | час реєстрації                                               |
| updated_at | `timestamptz`  | NOT NULL, DEFAULT `now()` | час останньої зміни                                          |
| deleted_at | `timestamptz`  | —                         | час м'якого видалення; порожній в активного користувача      |

**Індекси:** автоматичний унікальний на `email`.

**Зв'язки:** один-до-одного з `wallets`; один-до-багатьох з `rentals`.

### Таблиця `wallets`

**Призначення:** гаманець користувача. Баланс — підсумок усіх платежів гаманця.

| Стовпець  | Тип             | Обмеження                                          | Опис                                                                                                 |
| --------- | --------------- | -------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| wallet_id | `integer`       | PK, identity                                       | ідентифікатор гаманця                                                                                |
| user_id   | `integer`       | NOT NULL, UNIQUE, FK → `users` (ON DELETE CASCADE) | власник; один гаманець на користувача                                                                |
| balance   | `numeric(10,2)` | NOT NULL, DEFAULT 0                                | поточний баланс; може бути від'ємним, бо поїздку не можна залишити незавершеною через нестачу коштів |

**Індекси:** автоматичний унікальний на `user_id`.

**Зв'язки:** один-до-одного з `users`; один-до-багатьох з `payments`.

### Таблиця `tariffs`

**Призначення:** тарифи поїздок. Ціни не редагуються: для нових цін створюється новий тариф, а старий деактивується.

| Стовпець         | Тип            | Обмеження                              | Опис                           |
| ---------------- | -------------- | -------------------------------------- | ------------------------------ |
| tariff_id        | `integer`      | PK, identity                           | ідентифікатор тарифу           |
| tariff_name      | `varchar(50)`  | NOT NULL, UNIQUE                       | назва                          |
| unlock_fee       | `numeric(8,2)` | NOT NULL, CHECK `unlock_fee >= 0`      | вартість розблокування         |
| price_per_minute | `numeric(8,2)` | NOT NULL, CHECK `price_per_minute > 0` | ціна за хвилину                |
| is_active        | `boolean`      | NOT NULL, DEFAULT `true`               | чи діє тариф для нових поїздок |

**Індекси:** автоматичний унікальний на `tariff_name`.

**Зв'язки:** один-до-багатьох з `rentals`.

### Таблиця `parking_zones`

**Призначення:** паркувальні зони, де стоять самокати.

| Стовпець        | Тип            | Обмеження                      | Опис                                                                                    |
| --------------- | -------------- | ------------------------------ | --------------------------------------------------------------------------------------- |
| parking_zone_id | `integer`      | PK, identity                   | ідентифікатор зони                                                                      |
| address         | `varchar(255)` | NOT NULL, UNIQUE               | адреса                                                                                  |
| capacity        | `integer`      | NOT NULL, CHECK `capacity > 0` | максимум самокатів у зоні; заповненість перевіряє застосунок під час завершення поїздки |

**Індекси:** автоматичний унікальний на `address`.

**Зв'язки:** один-до-багатьох з `scooters`; один-до-багатьох з `rentals` (зона старту й зона завершення).

### Таблиця `scooters`

**Призначення:** самокати та їхній поточний стан.

| Стовпець        | Тип                   | Обмеження                                 | Опис                                                   |
| --------------- | --------------------- | ----------------------------------------- | ------------------------------------------------------ |
| scooter_id      | `integer`             | PK, identity                              | ідентифікатор самоката                                 |
| parking_zone_id | `integer`             | FK → `parking_zones` (ON DELETE RESTRICT) | поточна зона; порожня, поки самокат у поїздці          |
| serial_number   | `varchar(32)`         | NOT NULL, UNIQUE                          | серійний номер                                         |
| battery_level   | `smallint`            | NOT NULL, CHECK від 0 до 100              | заряд батареї, %                                       |
| scooter_status  | enum `scooter_status` | NOT NULL                                  | `available`, `rented`, `maintenance`, `decommissioned` |

**Обмеження на кілька стовпців:** `scooters_zone_by_status_chk` — самокат `available` стоїть у зоні, а `rented` зони не має.

**Індекси:** `scooters_zone_idx` на `parking_zone_id` — пошук самокатів у зоні; автоматичний унікальний на `serial_number`.

**Зв'язки:** багато-до-одного з `parking_zones`; один-до-багатьох з `rentals`.

### Таблиця `rentals`

**Призначення:** поїздки. Асоціативна таблиця між `users` і `scooters`, яка також зберігає тариф, зони й час.

| Стовпець      | Тип           | Обмеження                                           | Опис                                           |
| ------------- | ------------- | --------------------------------------------------- | ---------------------------------------------- |
| rental_id     | `integer`     | PK, identity                                        | ідентифікатор поїздки                          |
| user_id       | `integer`     | NOT NULL, FK → `users` (ON DELETE RESTRICT)         | хто їде                                        |
| scooter_id    | `integer`     | NOT NULL, FK → `scooters` (ON DELETE RESTRICT)      | на якому самокаті                              |
| tariff_id     | `integer`     | NOT NULL, FK → `tariffs` (ON DELETE RESTRICT)       | за яким тарифом                                |
| start_zone_id | `integer`     | NOT NULL, FK → `parking_zones` (ON DELETE RESTRICT) | зона старту                                    |
| end_zone_id   | `integer`     | FK → `parking_zones` (ON DELETE RESTRICT)           | зона завершення; порожня, поки поїздка активна |
| start_time    | `timestamptz` | NOT NULL, DEFAULT `now()`                           | час початку                                    |
| end_time      | `timestamptz` | —                                                   | час завершення; порожній, поки поїздка активна |

**Обмеження на кілька стовпців:**

- `rentals_end_after_start_chk` — `end_time > start_time`.
- `rentals_finish_fields_chk` — `end_time` і `end_zone_id` або обидва порожні (поїздка активна), або обидва заповнені (поїздка завершена).

**Індекси:**

- `rentals_user_active_uq` — частковий унікальний на `user_id` для `end_time is null`: не більше однієї активної поїздки на користувача.
- `rentals_scooter_active_uq` — те саме для `scooter_id`: самокат не може бути у двох поїздках одночасно.
- `rentals_user_start_idx` на `(user_id, start_time)` — історія поїздок користувача.

**Зв'язки:** багато-до-одного з `users`, `scooters`, `tariffs` і двічі з `parking_zones`; один-до-багатьох з `payments`.

### Таблиця `payments`

**Призначення:** журнал усіх операцій з гаманцем.

| Стовпець     | Тип                 | Обмеження                                     | Опис                                                            |
| ------------ | ------------------- | --------------------------------------------- | --------------------------------------------------------------- |
| payment_id   | `integer`           | PK, identity                                  | ідентифікатор платежу                                           |
| wallet_id    | `integer`           | NOT NULL, FK → `wallets` (ON DELETE RESTRICT) | гаманець                                                        |
| rental_id    | `integer`           | FK → `rentals` (ON DELETE RESTRICT)           | поїздка; порожня для поповнення                                 |
| payment_type | enum `payment_type` | NOT NULL                                      | `top_up` (поповнення) або `rental_charge` (списання за поїздку) |
| amount       | `numeric(10,2)`     | NOT NULL, CHECK `amount > 0`                  | сума                                                            |
| created_at   | `timestamptz`       | NOT NULL, DEFAULT `now()`                     | час операції                                                    |

**Обмеження на кілька стовпців:** `payments_rental_by_type_chk` — поповнення не має `rental_id`, а списання за поїздку обов'язково його має.

**Індекси:** `payments_wallet_created_idx` на `(wallet_id, created_at)` — платежі гаманця за період.

**Зв'язки:** багато-до-одного з `wallets`; багато-до-одного з `rentals` (необов'язковий).

## Рішення щодо дизайну

**Нормалізація — 3НФ.**

- 1НФ: усі значення атомарні, повторюваних груп немає — кожна поїздка й кожен платіж є окремим рядком.
- 2НФ: усі первинні ключі складаються з одного стовпця, тому часткових залежностей немає.
- 3НФ: неключові стовпці залежать лише від ключа своєї таблиці. Наприклад, ціна за хвилину зберігається в `tariffs`, а не в `rentals`; адреса — у `parking_zones`.

**Свідомі компроміси.**

- `wallets.balance` можна порахувати з платежів, але зберігаємо його, щоб не підсумовувати всю історію під час кожної перевірки. Баланс і платіж змінюються в одній транзакції, тому не розходяться.
- `scooter_status = 'rented'` дублює факт активної поїздки. Так простіше шукати вільні самокати; статус змінюється в тій самій транзакції, що й `rentals`.
- `payments.wallet_id` для платежу за поїздку можна визначити через поїздку, але він потрібен, бо в поповнень поїздки немає.

**Видалення.** `ON DELETE CASCADE` лише для `wallets.user_id`: гаманець не існує без власника. Решта зовнішніх ключів — `RESTRICT`, бо поїздки й платежі — це історія. Користувача з історією видаляємо м'яко (`deleted_at`).

**Індекси.** Створюємо лише під конкретні задачі: два часткові унікальні реалізують правило «одна активна поїздка», решта прискорює часті запити. PostgreSQL сам індексує PK і UNIQUE, але не зовнішні ключі.

**Типи.** Ключі — `integer generated always as identity`; гроші — `numeric` (без похибок округлення, як у `float`); час — `timestamptz` (зберігається в UTC); статуси — ENUM-типи.
