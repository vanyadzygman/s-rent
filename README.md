# S-Rent: Scooter Rental 

  **Course work in the discipline “Databases”**

## Опис

S-Rent - backend-сервіс оренди електросамокатів. Користувачі реєструються, поповнюють гаманець і беруть самокати в паркувальних зонах; поїздка тарифікується за хвилинами, а її вартість списується з гаманця. Проєкт демонструє проєктування реляційної БД у 3НФ, складні SQL-запити, транзакційні сценарії створення, оновлення й видалення даних, а також тестування й контейнеризацію.

## Члени команди

  <p align="left">
    <a href="https://t.me/vanyadzygman"><img src="https://img.shields.io/badge/Дзигман_І._О.-ІМ--51-0088cc?style=for-the-badge&logo=telegram&logoColor=white" alt="Дзигман І. О."/></a>
    <a href="https://t.me/saaayq"><img src="https://img.shields.io/badge/Юхимчук_К._С.-ІМ--51-0088cc?style=for-the-badge&logo=telegram&logoColor=white" alt="Юхимчук К. С."/></a>
  </p>

## Технології

  - Python 3.14, FastAPI
  - PostgreSQL
  - SQLAlchemy (Core)
  - pytest
  - Docker, Docker Compose

## Налаштування

  **1. Клонуйте репозиторій**
  ```bash
  git clone https://github.com/vanyadzygman/s-rent.git
  cd s-rent
  ```

  **2. Створіть файл зі змінними середовища**
  ```bash
  cp .env.example .env
  ```

  **3. Запустіть сервіси**
  ```bash
  docker compose up -d --build
  ```

  **4. Перевірте стан**
  ```bash
  docker compose ps
  ```
  Сервіс `db` має бути в статусі `healthy`, а `app` — запущений.

### Підключення до бази даних

  - **Консоль psql:**
    ```bash
    docker compose exec db psql -U srent -d srent
    ```
  - **GUI-клієнт** (pgAdmin, DBeaver, DataGrip): хост `localhost`, порт `5432`, назва БД, користувач і пароль — з файлу `.env`.

## Запуск додатку

  Після `docker compose up -d --build` додаток доступний за адресою:

  - **Swagger (усі ендпоінти):** http://localhost:8000/docs
  - **Перевірка роботи:** http://localhost:8000/health

  У Swagger кожен ендпоінт можна викликати з браузера: розгорнути його → **Try it out** → заповнити поля → **Execute**.

  Зупинити сервіси:
  ```bash
  docker compose down
  ```

## Запуск тестів

  **Усі тести**
  ```bash
  docker compose exec app python -m pytest
  ```

  **Окремий файл тестів**
  ```bash
  docker compose exec app python -m pytest test/system/test_health.py
  ```

  > [!NOTE]
  > Тести працюють в окремій базі даних `srent_test`: під час запуску її створюють заново зі схемою з `migrations/`, без демо-даних. Перед кожним тестом таблиці очищаються. Основна база `srent` не змінюється.

## Структура проєкту

  ```
  s-rent/
  ├── docker-compose.yml        # сервіси Docker: db і app
  ├── Dockerfile                # збирання образу додатку
  ├── requirements.txt          # Python-бібліотеки
  ├── .env.example              # шаблон змінних середовища
  ├── migrations/               # SQL, який PostgreSQL виконує під час першого запуску
  │   ├── 001_init_schema.sql   # типи, таблиці, ключі та обмеження
  │   ├── 002_indexes.sql       # індекси
  │   └── 003_seed.sql          # демо-дані
  ├── src/                      # код backend
  │   ├── main.py               # FastAPI-додаток, роутери, обробка помилок
  │   ├── db.py                 # підключення до БД
  │   ├── errors.py             # помилки застосунку (400, 404, 409)
  │   ├── tables.py             # опис таблиць для SQL builder
  │   ├── api/                  # ендпоінти
  │   ├── services/             # бізнес-логіка й транзакції
  │   └── repositories/         # SQL-запити
  ├── test/                     # тести
  │   ├── integration/          # сценарії та запити з базою даних
  │   ├── unit/                 # модульні тести окремих функцій
  │   └── system/               # службові: тестова база, помилки, /health
  ├── docs/
  │   ├── schema.md             # опис схеми БД і рішень щодо дизайну
  │   ├── queries.md            # прості й аналітичні запити
  │   ├── CONTRIBUTIONS.md      # внески учасників
  │   └── er-diagram.png        # ER-діаграма
  └── .vscode/settings.json     # налаштування VS Code для проєкту
  ```

## Документація

  - [Схема бази даних](docs/schema.md): таблиці, зв'язки, обмеження, індекси й рішення щодо дизайну
  - [ER-діаграма](docs/er-diagram.png)
  - [Запити](docs/queries.md): прості й аналітичні SQL-запити
  - [Внески команди](docs/CONTRIBUTIONS.md)

## Приклади API

  | Метод | Адреса | Що робить |
  |:---|:---|:---|
  | `POST` | `/users` | реєстрація користувача з гаманцем |
  | `POST` | `/users/{user_id}/top-up` | поповнення гаманця |
  | `DELETE` | `/users/{user_id}` | м'яке видалення користувача |
  | `GET` | `/users?search=...` | пошук користувачів за прізвищем |
  | `GET` | `/users/{user_id}/payments` | платежі користувача за період |
  | `GET` | `/zones/revenue` | дохід паркувальних зон за місяцями |
  | `POST` | `/rentals` | початок поїздки |
  | `POST` | `/rentals/{rental_id}/finish` | завершення поїздки й оплата |
  | `GET` | `/rentals` | історія поїздок користувача за період |
  | `GET` | `/rentals/rating` | рейтинг користувачів за кількістю поїздок |
  | `GET` | `/scooters/available` | вільні самокати в зоні |
  | `DELETE` | `/scooters/{scooter_id}` | видалення самоката без історії |
  | `GET` | `/health` | перевірка роботи додатку |

  Приклади нижче отримано на демо-даних.

  <details>
  <summary><b>Реєстрація користувача</b> — <code>POST /users</code></summary>

  Запит:
  ```json
  {
    "first_name": "Тарас",
    "last_name": "Демченко",
    "email": "taras.demchenko@example.com",
    "phone": "+380501110011"
  }
  ```
  Відповідь `201`:
  ```json
  {
    "user": {
      "user_id": 11,
      "first_name": "Тарас",
      "last_name": "Демченко",
      "email": "taras.demchenko@example.com",
      "phone": "+380501110011",
      "created_at": "2026-12-10T01:40:01.614841+00:00",
      "updated_at": "2026-12-10T01:40:01.614841+00:00",
      "deleted_at": null
    },
    "wallet": {
      "wallet_id": 11,
      "user_id": 11,
      "balance": 0.0
    }
  }
  ```
  </details>

  <details>
  <summary><b>Поповнення гаманця</b> — <code>POST /users/11/top-up</code></summary>

  Запит:
  ```json
  {"amount": 200}
  ```
  Відповідь `200`:
  ```json
  {
    "balance": 200.0,
    "payment": {
      "payment_id": 48,
      "wallet_id": 11,
      "rental_id": null,
      "payment_type": "top_up",
      "amount": 200.0,
      "created_at": "2026-12-10T01:40:01.642088+00:00"
    }
  }
  ```
  </details>

  <details>
  <summary><b>Початок поїздки</b> — <code>POST /rentals</code></summary>

  Запит:
  ```json
  {"user_id": 11, "scooter_id": 1, "tariff_id": 2}
  ```
  Відповідь `201`:
  ```json
  {
    "rental_id": 33,
    "user_id": 11,
    "scooter_id": 1,
    "tariff_id": 2,
    "start_zone_id": 1,
    "end_zone_id": null,
    "start_time": "2026-12-10T01:40:01.649431+00:00",
    "end_time": null
  }
  ```
  Якщо на балансі не вистачає коштів, відповідь `409`:
  ```json
  {"detail": "Недостатньо коштів для початку поїздки"}
  ```
  </details>

  <details>
  <summary><b>Завершення поїздки</b> — <code>POST /rentals/33/finish</code></summary>

  Запит:
  ```json
  {"end_zone_id": 2}
  ```
  Відповідь `200`:
  ```json
  {
    "rental": {
      "rental_id": 33,
      "user_id": 11,
      "scooter_id": 1,
      "tariff_id": 2,
      "start_zone_id": 1,
      "end_zone_id": 2,
      "start_time": "2026-12-10T01:40:01.649431+00:00",
      "end_time": "2026-12-10T01:40:01.668755+00:00"
    },
    "minutes": 1,
    "cost": 19.5,
    "balance": 180.5
  }
  ```
  Якщо зона завершення заповнена (`"end_zone_id": 4`), відповідь `409`:
  ```json
  {"detail": "Паркувальна зона заповнена"}
  ```
  </details>

  <details>
  <summary><b>Дохід паркувальних зон</b> — <code>GET /zones/revenue?min_revenue=700</code></summary>

  Відповідь `200`:
  ```json
  [
    {"address": "вул. Хрещатик, 22", "month": "2026-10", "rides": 4, "revenue": 738.0},
    {"address": "вул. Хрещатик, 22", "month": "2026-11", "rides": 6, "revenue": 971.0}
  ]
  ```
  </details>
