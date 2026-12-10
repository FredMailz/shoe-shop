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

## Постоянное хранение и сети

### Назначение тома `db_data`

Файлы PostgreSQL лежат в именованном томе `db_data`, объявленном в `compose.yaml` и смонтированном в `/var/lib/postgresql/data`:

```
services:
  db:
    volumes:
      - db_data:/var/lib/postgresql/data

volumes:
  db_data:
```

Том живёт отдельно от контейнера: `docker compose down` и `docker compose up -d --force-recreate db` пересоздают контейнер, но данные остаются в томе. Фактическое имя в Docker включает префикс проекта — `shoe-shop_db_data`; уточняйте его командой `docker volume ls`, а не угадывайте.

### Резервная копия и восстановление

Порядок важен: сначала копия, затем изменение схемы хранения. Данные из прежнего контейнера в новый том сами не переходят.

```
mkdir backups                                     # каталог исключён в .gitignore

docker compose exec db pg_dump -U shoe_user -d shoe_store -f /tmp/shoe_store_before_volume.sql
docker compose cp db:/tmp/shoe_store_before_volume.sql ./backups/shoe_store_before_volume.sql

docker compose down                               # без -v: том не трогаем
docker compose up --build -d

docker compose cp ./backups/shoe_store_before_volume.sql db:/tmp/restore.sql
docker compose exec db psql -v ON_ERROR_STOP=1 -U shoe_user -d shoe_store -f /tmp/restore.sql

docker compose exec db psql -U shoe_user -d shoe_store -c \
  "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';"
docker compose run --rm db-check
```

Дамп содержит данные магазина, поэтому `backups/` добавлен в `.gitignore` и в репозиторий не попадает.

### Сетевые адреса

| Кто подключается | Адрес | Почему |
|---|---|---|
| Сервис `db-check` внутри Compose | `db:5432` | имя сервиса разрешается встроенным DNS Docker, порт внутренний |
| Приложение PyQt5 на хосте | `127.0.0.1:5433` | опубликованный порт `127.0.0.1:${POSTGRES_HOST_PORT:-5433}:5432` |

Оба сервиса подключены к пользовательской сети `shoe-backend` (driver `bridge`), поэтому `db-check` видит `db` по имени. Публикация порта привязана к `127.0.0.1`: база доступна только с локального интерфейса хоста и не выставлена в локальную сеть.

### Предупреждение о `down -v`

- `docker compose stop` — останавливает контейнеры; сами контейнеры и данные сохраняются;
- `docker compose down` — удаляет контейнеры и сеть; данные в именованном томе остаются;
- `docker compose down -v` — удаляет и тома, объявленные в проекте: **учебная база будет потеряна**.

Не выполняйте `docker compose down -v`, `docker volume prune` и `docker volume rm` без резервной копии и без согласования с преподавателем.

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

## Сборка исполняемого файла

Приложение упаковывается в Windows-сборку PyInstaller в режиме `onedir`.
Сборка выполняется в Windows в том же семействе ОС, где будет работать
результат: PyInstaller не умеет собирать Windows EXE на Linux.

### Команды

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install pyinstaller

# первая сборка — с консольным окном, чтобы видеть сообщения об ошибках
python -m PyInstaller --noconfirm --clean --onedir --name ShoeStore main.py

# повторные сборки — по spec-файлу, где уже включён каталог resources
python -m PyInstaller --noconfirm --clean ShoeStore.spec
```

`ShoeStore.spec` хранится в репозитории: он фиксирует параметры сборки,
поэтому повторная сборка не требует длинной командной строки.
Ключевой параметр — `datas=[('resources', 'resources')]` в вызове `Analysis`.
Конфликтующие опции одновременно в командной строке и в spec не указываются.

### Почему пути вычисляются, а не заданы жёстко

| Что ищем | В исходниках | В сборке onedir |
|---|---|---|
| `resources` | `Path(__file__).parent.parent / "resources"` | `Path(sys._MEIPASS) / "resources"` (каталог `_internal`) |
| `config.ini` | корень проекта | каталог `ShoeStore.exe` (`Path(sys.executable).parent`) |

Функции `resources_dir()` в `app/catalog_window.py` и `external_config_path()`
в `app/config.py` различают режимы по признаку `sys.frozen`. Конфигурация
специально остаётся **вне** `_internal`, чтобы менять параметры подключения
без пересборки.

### Что попадает в сборку и что нет

- Внутри: код приложения, интерпретатор Python, PyQt5, psycopg2, каталог `resources`.
- Снаружи: `config.ini` рядом с EXE.
- Не попадает: PostgreSQL, Docker Desktop, `.env`, `config.ini` с реальным
  паролем, каталог `.git`, виртуальное окружение.

Сборка `dist/ShoeStore` передаётся целиком: одиночный EXE без каталога
`_internal` не запускается.

### Комплект поставки

```
ShoeStore-release/
├── application/ShoeStore/      сборка onedir
├── deployment/                 compose.yaml, .env.example, database/shoe_store.sql
├── config.ini.example
├── README.md
└── INSTALL.md
```

Порядок развёртывания для получателя описан в [INSTALL.md](INSTALL.md).

## Автор

FredMailz
