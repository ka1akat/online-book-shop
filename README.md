# Online Book Shop

**Lecture:** Friday, 13:00-16:00 · **Group:** 3, "Online Shop for books" · **Team:** 3 · **Project:** Online Book Shop

| Student ID | GitHub username | My contribution |
|---|---|---|
| 24B032110 | [pvpmoldyr](https://github.com/pvpmoldyr) | Security and roles: 5 employee roles and permissions, refunds, support tickets with replies and deadlines, audit log, login lock, password reset |
| 24B030290 | [ayaulvm](https://github.com/ayaulvm) | Order process: 15-minute reservation, payment in one transaction, reservation cancel, free delivery rule, concurrency (race) tests |
| 24B031781 | [ka1akat](https://github.com/ka1akat) | Application development: Angular frontend, reviews and filters, waiting list and notifications, My orders, Wishlist, My Account, Top rated, "For you", back-in-stock e-mail, deploy to Render, site design |
| 24B032015 | [Sabina385](https://github.com/Sabina385) | Database: models and ERD, 40-book catalog with translation, categories, delivery addresses, shop reviews, book details, promo codes, delivery status, staff page |
| 24B032184 | [vuvpiv](https://github.com/vuvpiv) | Systems analysis: requirements v2-v5, use-case model, tables review, acceptance tests, test reports, defect fixes DEF-03 and DEF-04 |

## What the system does

An online book shop. A customer browses the catalog (shelf or grid), searches and filters books, reads reviews,
adds books to the cart and places an order: the books are **reserved for 15 minutes**, and after payment the stock
goes down **in one transaction**, so the last copy can never be sold twice. Registered customers have a personal
account (orders, wishlist, "Notify me" waiting list with an e-mail when a book is back, "For you" picks, photo).
Employees work in the Django admin panel with 5 roles (warehouse, finance, support, manager, admin).

**Live version:** https://online-book-shop-xkbi.onrender.com (the free server sleeps - the first request can take about a minute)

## How to run

Needed: Git, Python 3.10+ (the server uses 3.12), Node.js 18.19+ (20 or 22 LTS) with npm.

```bash
git clone https://github.com/ka1akat/online-book-shop.git
cd online-book-shop/backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_books                                  # or: python manage.py loaddata ../seed/catalog.json
python manage.py seed_employees --password <choose-a-password>
python manage.py runserver                                   # API: http://localhost:8000, admin: /admin/
```

In a second terminal:

```bash
cd online-book-shop/frontend
npm install
npm start                                                    # site: http://localhost:4200
```

Demo logins: customer - register any e-mail with **Sign up**; admin panel - `demo_admin` (or `demo_warehouse`,
`demo_finance`, `demo_support`, `demo_manager`) with the password you gave to `seed_employees`.
Environment variables are listed in [`.env.example`](.env.example) - no passwords or API keys are stored in the repository.

## Demo components (end-term)

| Component | Status | Where |
|---|---|---|
| 5+ functions | Works - catalog, cart and order with 15-min reservation, payment, refund, reviews and ratings, waiting list + e-mail, wishlist, support tickets, recommendations, My Account | `backend/shop/views.py`, `backend/shop/services.py`, `frontend/src/app/pages/` |
| Multi-language | Works - EN / RU switch, all pages and all 40 books translated | `frontend/src/app/services/language.service.ts`, `catalog-translations.ts` |
| Search | Works - search by title or author with suggestions, filters by category, price, rating, sorting | `GET /api/products/?search=`, `frontend/src/app/pages/catalog/` |
| Admin panel | Works - Django admin with 5 roles, stock log, refunds, tickets, reports, audit log | `backend/shop/admin.py` |

## Repository

| Folder / file | What is inside |
|---|---|
| `backend/` | Django REST API, business logic, admin panel, tests (`python manage.py test`) |
| `frontend/` | Angular 19 site |
| `docs/` | aim and objectives, competitors and SWOT, requirements, use-case diagram, ER diagram, test reports |
| `seed/` | demo data (`catalog.json`) and how to load it |
| `AI_USAGE.md` | which AI tools we used, for what, and what we checked or changed |
| `.env.example` | names of the environment variables (no real values) |

---

# Подробная инструкция (на русском)

## Живая версия (Render)

| Что | Адрес |
|---|---|
| Сайт (Angular) | https://online-book-shop-xkbi.onrender.com |
| API (Django REST) | https://online-book-shop-api.onrender.com/api/products/ |
| Админка Django | https://online-book-shop-api.onrender.com/admin/ |

Бесплатный сервер засыпает через 15 минут без посетителей: первый запрос может идти около минуты.
Перед показом откройте сайт заранее.

### Демо-логины для админки (по одному на роль)

| Роль | Логин | Что может |
|---|---|---|
| Склад | `demo_warehouse` | книги и остатки, журнал склада |
| Финансы | `demo_finance` | платежи и возвраты, отчёт о продажах |
| Поддержка | `demo_support` | обращения покупателей, статус доставки |
| Менеджер | `demo_manager` | всё для чтения, отчёты, промокоды, статус доставки |
| Админ | `demo_admin` | всё, включая пользователей и роли |

Пароль у всех один. Он **не хранится в репозитории** (репозиторий публичный): его задаёт переменная
`DEMO_EMPLOYEE_PASSWORD` в Render → `online-book-shop-api` → Environment, а команде он есть в общем чате.
При каждом деплое `build.sh` запускает `seed_employees --password "$DEMO_EMPLOYEE_PASSWORD" --reset`.
Локально: `python manage.py seed_employees --password <ваш пароль>`.

Учебный интернет-магазин книг (KBTU, Online Shop Team).
Первая версия делает **главное действие** из Task 9:

> Покупатель кладёт книгу в корзину → оформляет заказ (книги бронируются на 15 минут, BR-01) →
> оплачивает → склад уменьшается **одной транзакцией**, поэтому книгу, которой нет, продать нельзя
> (проблема overselling из Task 04).

## Из чего состоит проект

Проект — это две отдельные программы, которые общаются друг с другом:

```
bookshop/
├── backend/    ← Django REST: сервер + база данных (порт 8000)
└── frontend/   ← Angular: сайт, который видит покупатель (порт 4200)
```

Angular показывает страницы. Когда нужны данные (список книг, оформить заказ), он отправляет
HTTP-запрос в Django. Django работает с базой данных и отвечает в формате JSON.

### backend/ — Django

| Файл | Зачем он нужен |
|---|---|
| `manage.py` | «Пульт управления» Django: через него запускаются все команды (`runserver`, `migrate`…) |
| `requirements.txt` | Список Python-библиотек, которые нужно установить |
| `config/settings.py` | Настройки: какая база данных, какие приложения подключены, CORS |
| `config/urls.py` | Главные адреса: `/admin/` и `/api/` |
| `shop/models.py` | **Таблицы базы данных** — те же 6, что в Task 9 (customers, products, orders, order_items, payments, stock_log) |
| `shop/migrations/` | Инструкции, по которым Django создаёт таблицы в базе (сгенерированы автоматически) |
| `shop/services.py` | **Бизнес-логика**: бронь на 15 минут и транзакция оплаты |
| `shop/serializers.py` | Переводят данные из базы в JSON и проверяют то, что прислал Angular |
| `shop/views.py` | «Двери» API: принимают запрос и возвращают ответ |
| `shop/urls.py` | Адреса API (`/api/products/`, `/api/orders/` …) |
| `shop/admin.py` | Админка Django — смотреть и менять таблицы без SQL |
| `shop/tests.py` | Автотесты главного действия |
| `shop/management/commands/seed_books.py` | Команда, которая добавляет 5 книг из Task 9 |

### frontend/ — Angular

| Файл | Зачем он нужен |
|---|---|
| `package.json` | Список JavaScript-библиотек и команды (`npm start`) |
| `src/index.html` | Единственная HTML-страница, внутрь неё Angular вставляет весь сайт |
| `src/styles.css` | Общий дизайн сайта |
| `src/app/app.component.*` | Шапка сайта + место для текущей страницы |
| `src/app/app.routes.ts` | Какой адрес открывает какую страницу |
| `src/app/app.config.ts` | Подключение роутера и HttpClient |
| `src/app/models.ts` | Описание формы данных (книга, заказ, оплата) |
| `src/app/services/api.service.ts` | Все запросы к Django в одном месте |
| `src/app/services/cart.service.ts` | Корзина (хранится в браузере, пока заказ не оформлен) |
| `src/app/pages/catalog/` | Страница «Каталог» |
| `src/app/pages/cart/` | Страница «Корзина» + форма покупателя |
| `src/app/pages/order/` | Страница заказа: таймер брони, оплата, история попыток оплаты |

## Как запустить на Mac

### 0. Что должно быть установлено (один раз)

Откройте **Терминал** и проверьте:

```bash
python3 --version   # нужен 3.10 или новее
node --version      # нужен 18.19 или новее (лучше 20 или 22)
```

Если чего-то нет — скачайте установщик: Python с https://www.python.org/downloads/ ,
Node.js (LTS) с https://nodejs.org/ .

### 1. Запустить backend (первое окно Терминала)

```bash
cd ~/Downloads/bookshop/backend          # перейти в папку backend (путь — где лежит проект)
python3 -m venv venv                      # создать «виртуальное окружение» — отдельную папку для библиотек проекта
source venv/bin/activate                  # включить его (в начале строки появится (venv))
pip install -r requirements.txt           # установить Django и остальные библиотеки
python manage.py migrate                  # создать таблицы в базе данных по models.py
python manage.py seed_books               # добавить 5 книг из Task 9
python manage.py runserver                # запустить сервер на http://localhost:8000
```

Окно не закрывайте — сервер работает, пока оно открыто. Остановить: `Control + C`.

В следующий раз достаточно: `cd …/backend`, `source venv/bin/activate`, `python manage.py runserver`.

### 2. Запустить frontend (второе окно Терминала: `Command + T`)

```bash
cd ~/Downloads/bookshop/frontend
npm install        # скачать библиотеки Angular в папку node_modules (только первый раз, ~1–2 мин)
npm start          # запустить сайт на http://localhost:4200
```

Откройте в браузере **http://localhost:4200** — это и есть сайт.

## Как проверить главное действие

1. В каталоге у **Atomic Habits** склад 0 — кнопка неактивна («Нет в наличии»).
2. Положите в корзину, например, 2 × «1984» и «The Little Prince».
3. В корзине заполните имя и email → **Оформить заказ**. Заказ получает статус `reserved`, идёт таймер 15 минут.
   В каталоге у «1984» теперь «Осталось 5» — 2 книги забронированы за вами.
4. Оплата — это имитация банка:
   - карта `4111 1111 1111 0000` (заканчивается на 0000) → банк отказывает, попытка сохраняется как `failed`, склад не меняется;
   - любая другая карта из 16 цифр, например `4111 1111 1111 1111` → `success`.
5. После успешной оплаты: статус `paid`, склад уменьшен, в STOCK_LOG запись `-2, sale, payment-system`.
   У заказа видно 2 попытки оплаты — это связь **ORDERS 1 : M PAYMENTS**.

### Посмотреть таблицы

```bash
python manage.py createsuperuser     # придумать логин и пароль для админки
```

Затем откройте http://localhost:8000/admin/ — там все 6 таблиц.

API можно открыть прямо в браузере:
- http://localhost:8000/api/products/ — каталог
- http://localhost:8000/api/products/low-stock/ — книги, которых меньше 10 (запрос из Task 9)
- http://localhost:8000/api/orders/1/ — заказ №1

### Запустить автотесты

```bash
python manage.py test
```

Тесты проверяют: бронь, запрет overselling, транзакцию оплаты, неудачную + удачную оплату,
истёкшую бронь, CHECK `stock_quantity >= 0` и запрет удалять покупателя с заказами (ON DELETE RESTRICT).

## PostgreSQL вместо SQLite

По умолчанию используется **SQLite** — база в одном файле `backend/db.sqlite3`, ничего ставить не нужно.
Чтобы работать с PostgreSQL (как в Task 9):

1. В pgAdmin создайте новую базу `bookshop` (не `online_shop`, чтобы не задеть командную базу).
2. Перед командами Django в том же окне Терминала выполните:

```bash
export DB_ENGINE=postgres DB_NAME=bookshop DB_USER=postgres DB_PASSWORD=ваш_пароль
python manage.py migrate
python manage.py seed_books
python manage.py runserver
```

Таблицы в pgAdmin будут называться так же, как в Task 9: `customers`, `products`, `orders`, `order_items`, `payments`, `stock_log`.

## Как это связано с Task 9

| В Task 9 | В коде |
|---|---|
| 6 таблиц, PK и FK | `shop/models.py` |
| CHECK `stock_quantity >= 0`, `price > 0`, `quantity >= 1` | `constraints` в `models.py` |
| `email`, `transaction_id` UNIQUE | `unique=True` в `models.py` |
| ON DELETE RESTRICT | `on_delete=models.PROTECT` |
| BR-01: бронь 15 минут | `create_order()` и `expire_reservations()` в `services.py` |
| Транзакция BEGIN … COMMIT / ROLLBACK | `pay_order()` в `services.py` (`transaction.atomic`) |
| `UPDATE … WHERE stock_quantity >= 1` | `Product.objects.filter(stock_quantity__gte=…).update(…)` |
| SELECT книг, которых меньше 10 | `/api/products/low-stock/` (`LowStockView` в `views.py`) |

## Роли и доступ сотрудников
Сотрудник = пользователь Django + запись в Employee с ролью
(warehouse, finance, support, manager, admin). Права определяет роль
(`shop/permissions.py`); покупатели в админку не заходят.

Создать сотрудника: `/admin/` → Users → Add user → блок Employee → Role.
Правки склада сотрудником пишутся в STOCK_LOG с его логином.
Тесты ролей: `python manage.py test shop`.

## Что ещё не сделано
- Регистрация и вход покупателя (сейчас покупатель определяется по email).
- Страница для Inventory Manager (пока — Django admin).
- Таблицы ADDRESSES и CATEGORIES (план из Task 9).
- Настоящий платёжный сервис вместо имитации.
