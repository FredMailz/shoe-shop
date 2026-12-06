# ShoeShop — система оформления заказов обуви

Учебный проект: десктопное приложение для просмотра каталога обуви и оформления заказов.
Текущий этап — главная форма с каталогом моделей обуви из базы данных PostgreSQL.

## Возможности

- просмотр каталога моделей обуви: изображение, категория, производство, наименование, состав, цена;
- расчёт цены со скидкой 25 % для товаров, по которым не было заказов в предыдущем календарном месяце (рядом выводится цена без скидки);
- подпись количества («много», если суммарно по всем размерам больше пяти пар, иначе «мало»);
- подсветка светло-красным цветом позиций, доступных для заказа меньше или равно трём парам;
- картинка-заглушка `resources/picture.png`, если у товара нет изображения.

Фильтрация, сортировка и поиск на текущем этапе не реализованы — они относятся к следующей задаче.

## Требования

- Python 3.10
- PostgreSQL 14
- библиотеки из файла `requirements.txt` (PyQt5, psycopg2-binary)

## Установка и запуск

1. Клонировать репозиторий:
   `git clone https://github.com/FredMailz/shoe-shop.git` и перейти в папку проекта `cd shoe-shop`
2. Создать окружение и установить зависимости:
   `python -m venv venv`, `venv\Scripts\activate` (Windows), `pip install -r requirements.txt`
3. Создать базу данных и загрузить в неё схему с данными:
   `psql -U postgres -c "CREATE DATABASE shoe_store ENCODING 'UTF8'"`
   `psql -U postgres -d shoe_store -f database/shoe_store.sql`
4. Создать файл настроек подключения:
   скопировать `config.ini.example` в `config.ini` и указать в нём хост, порт, имя базы, пользователя и пароль.
   Файл `config.ini` в репозиторий не попадает.
5. Запустить приложение: `python main.py`

## Запуск PostgreSQL через Docker Compose

База данных PostgreSQL 14 запускается в контейнере, графическое приложение PyQt5 работает на хосте и подключается к опубликованному порту.

### Предварительные требования

- Docker Desktop с Linux-контейнерами (на Windows — с включённым WSL 2), Docker Engine и плагин Docker Compose v2;
- свободный локальный порт 5433 (порт 5432 обычно занят локальной установкой PostgreSQL);
- доступ в интернет при первой загрузке образов `postgres:14` и `python:3.10-slim`.

### Создание `.env`

Скопируйте `.env.example` в `.env` и задайте собственный локальный пароль:

```
copy .env.example .env      # Windows
cp .env.example .env        # Linux / WSL
```

Переменные: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST_PORT`. Файл `.env` в репозиторий не попадает — он указан в `.gitignore`.

### Запуск

```
docker compose config --quiet    # проверка синтаксиса и подстановки переменных
docker compose up --build -d     # сборка образа db-check, запуск db и db-check
docker compose ps -a             # db — Up (healthy), db-check — Exited (0)
docker compose logs --tail=40 db-check
```

Сервис `db-check` выполняет разовую диагностическую проверку, поэтому его состояние `Exited (0)` после успешного запуска — норма.

### Импорт базы

```
docker compose cp database/shoe_store.sql db:/tmp/shoe_store.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U shoe_user -d shoe_store -f /tmp/shoe_store.sql
docker compose run --rm db-check       # ожидаемый вывод: OK: база=shoe_store; таблиц=10
```

### Адрес подключения приложения

Файл `config.ini`:

```
[database]
host = localhost
port = 5433
name = shoe_store
user = shoe_user
password = <локальный пароль>
```

- `localhost:5433` — адрес для приложения на хосте: Compose публикует порт 5433, внутри контейнера это 5432;
- `db:5432` — адрес внутри сети Compose, так к базе обращается сервис `db-check`. Имя `localhost` внутри контейнера указывает на сам контейнер, поэтому для `db-check` оно не подходит.

### Проверка и остановка

```
python main.py              # каталог загружается из контейнерной БД
docker compose stop         # остановка без удаления контейнеров
docker compose start        # повторный запуск, данные сохраняются
```

Не используйте `docker compose down -v`: ключ `-v` удаляет тома вместе с данными базы.

## Структура репозитория

- `main.py` — точка входа приложения
- `app/` — модули приложения: `config.py` (чтение `config.ini`), `database.py` (подключение и запросы), `pricing.py` (скидка и расчётный период), `stock.py` (подписи и пороги наличия), `catalog_window.py` (главное окно)
- `resources/` — изображения товаров (`resources/images/`) и картинка-заглушка `picture.png`
- `database/` — скрипт базы данных `shoe_store.sql` (схема и данные)
- `docs/` — ER-диаграмма базы данных `er_diagram.pdf`

## ER-диаграмма базы данных

Файл: `docs/er_diagram.pdf`. СУБД — PostgreSQL 14, база `shoe_store`.

Основные таблицы:

- `roles` — роли пользователей (Администратор, Менеджер, Авторизованный пользователь);
- `users` — пользователи: фамилия, имя, отчество, логин, роль (`role_id` → `roles`);
- `categories`, `subcategories` — категория и подкатегория товара (`subcategories.category_id` → `categories`);
- `manufacturers` — производители;
- `products` — модели обуви: наименование, изображение, описание, состав, цена и ссылки на подкатегорию и производителя;
- `sizes` — справочник размеров;
- `stock_items` — товарные позиции (сочетание модели и размера) и доступное для заказа количество (`product_id` → `products`, `size_id` → `sizes`);
- `orders` — заказы: дата заказа и клиент (`user_id` → `users`);
- `order_items` — состав заказа: товарная позиция, количество, цена за единицу (`order_id` → `orders`, `stock_item_id` → `stock_items`).

Связи: `roles` 1—N `users` 1—N `orders` 1—N `order_items` N—1 `stock_items` N—1 `products` N—1 `subcategories` N—1 `categories`;
`products` N—1 `manufacturers`; `stock_items` N—1 `sizes`.

Итоговая сумма по заказу не хранится, а вычисляется как `SUM(quantity * unit_price)` по строкам `order_items`,
поэтому она всегда согласована с составом заказа.

## Автор

FredMailz
