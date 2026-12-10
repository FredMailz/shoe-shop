# Установка и запуск ShoeStore

Комплект поставки содержит готовую сборку приложения для Windows и файлы
инфраструктуры. Сервер PostgreSQL **не входит** в `ShoeStore.exe`: приложение
обращается к базе по сети, поэтому перед запуском нужно поднять контейнер с
PostgreSQL и выполнить первичный импорт данных.

## Требования

- Windows 10/11;
- Docker Desktop с Linux-контейнерами и Docker Compose;
- свободное место на диске около 300 МБ (сборка onedir занимает около 170 МБ);
- свободный локальный порт **5433** (порт публикуется только на 127.0.0.1).

Исходный код, Python и PyInstaller для запуска готовой сборки не требуются.

## Состав комплекта

```
ShoeStore-release/
├── application/ShoeStore/      готовая сборка: ShoeStore.exe и каталог _internal
├── deployment/
│   ├── compose.yaml            PostgreSQL 14, том db_data, сервис db-check
│   ├── .env.example            образец переменных для базы
│   └── database/shoe_store.sql скрипт создания таблиц и учебных данных
├── config.ini.example          образец конфигурации подключения
├── README.md
└── INSTALL.md
```

## Шаг 1. Подготовка базы

1. Запустите Docker Desktop и дождитесь состояния «Engine running».
2. В каталоге `deployment` создайте файл `.env` на основе `.env.example`:

   ```powershell
   Copy-Item .\.env.example .\.env
   ```

3. Откройте `.env` и задайте локальный пароль в `POSTGRES_PASSWORD`.
   Пароль должен совпадать со значением `password` в `config.ini`.
   Файл `.env` в комплект не входит и в Git не передаётся.

## Шаг 2. Запуск инфраструктуры

```powershell
cd .\deployment
docker compose up -d
docker compose ps
docker compose run --rm db-check
```

Ожидаемый результат: контейнер базы в состоянии `Up (healthy)`, сервис
`db-check` печатает `OK: база=shoe_store; таблиц=N`.

## Шаг 3. Первичный импорт SQL (только для пустой базы)

Импорт выполняется **один раз** после первого запуска Compose, пока база пуста:

```powershell
docker compose exec -T db psql -U shoe_user -d shoe_store `
  -f /tmp/shoe_store.sql
```

Для этого скопируйте скрипт в контейнер:

```powershell
docker compose cp .\database\shoe_store.sql db:/tmp/shoe_store.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U shoe_user `
  -d shoe_store -f /tmp/shoe_store.sql
```

Проверка результата:

```powershell
docker compose exec db psql -U shoe_user -d shoe_store `
  -c "SELECT COUNT(*) AS tables FROM information_schema.tables WHERE table_schema='public';"
```

Для уже заполненной базы повторный импорт без предварительной проверки
**недопустим**: скрипт создаёт таблицы и вставляет строки, поэтому повторный
запуск приведёт к ошибкам первичных ключей. Если база уже содержит данные,
импорт пропускается. При необходимости начать заново используйте
`docker compose down -v` осознанно: команда удаляет том `db_data` вместе с
данными.

## Шаг 4. Настройка подключения

1. Скопируйте `config.ini.example` в `config.ini`.
2. Разместите `config.ini` **в одном каталоге с `ShoeStore.exe`**:

   ```
   application/ShoeStore/ShoeStore.exe
   application/ShoeStore/config.ini
   application/ShoeStore/_internal/...
   ```

   Функция `external_config_path()` в сборке определяет каталог файла настроек
   как каталог запускаемого файла (`Path(sys.executable).parent`), поэтому
   конфигурацию можно менять без пересборки. Внутри `_internal` файл
   настроек не ищется.
3. Проверьте параметры:

   ```ini
   [database]
   host = 127.0.0.1
   port = 5433
   name = shoe_store
   user = shoe_user
   password = <локальный пароль из deployment/.env>
   ```

## Шаг 5. Запуск приложения

```powershell
cd .\application\ShoeStore
.\ShoeStore.exe
```

Приложение можно запускать двойным щелчком по `ShoeStore.exe` из любой
текущей папки: пути к ресурсам и настройкам не зависят от рабочего каталога.
Ожидаемый результат — окно «ShoeShop — каталог обуви» с изображениями и
данными из PostgreSQL.

## Шаг 6. Остановка инфраструктуры

```powershell
cd .\deployment
docker compose stop
```

Команда `docker compose down` удаляет контейнеры и сеть, но сохраняет том
`db_data` с данными. Команда `docker compose down -v` удаляет и том — данные
будут потеряны.

## Типичные проблемы

| Симптом | Причина | Действия |
|---|---|---|
| Окно не открывается, ошибка `Could not load the Qt platform plugin "windows"` | Повреждён каталог `_internal` или конкурирующие библиотеки Qt в PATH | Копировать каталог `application/ShoeStore` целиком, не переносить один EXE |
| Сообщение «Файл config.ini не найден» | `config.ini` отсутствует рядом с EXE | Создать файл по `config.ini.example` в каталоге `ShoeStore.exe` |
| В окне нет изображений, в консоли `Pixmap is a null pixmap` | В сборку не попал каталог `resources` | Пересобрать с `datas=[('resources', 'resources')]` в spec-файле |
| «Не удалось подключиться к базе данных» | Контейнер базы остановлен или неверны порт/пароль | `docker compose ps`, `docker compose start db`, сверить `config.ini` и `.env` |

Безопасная проверка подключения без вывода пароля на экран:

```powershell
docker compose exec -T db psql -U shoe_user -d shoe_store -c "SELECT 1;"
docker compose run --rm db-check
```

Не публикуйте `.env` и `config.ini` с реальным паролем: они не входят в
комплект и не должны попадать в архив или репозиторий.
