# Автоматизированная информационная система "Учёт записи на тренировки в спортивном клубе"


## Описание проекта

IRON HOUSE — настольное приложение для спортивного клуба. Администратор оформляет абонементы и составляет расписание, клиент выбирает занятие, а тренер видит список участников и отмечает посещаемость.

Система учитывает бронь места и вход в зал отдельно. Когда клиент записывается на занятие, в группе становится на одно свободное место меньше. Посещение списывается с абонемента при регистрации прихода.

## Используемые технологии

| Технология | Назначение |
| --- | --- |
| Python 3.13 и PySide6 | Логика приложения и графический интерфейс |
| PostgreSQL 18 | Хранение данных и расчёт спортивных разрядов |
| SQLAlchemy и Psycopg 3 | Работа с базой данных |
| bcrypt | Хеширование паролей |
| python-dotenv | Загрузка настроек подключения |
| QPdfWriter (PySide6) | Формирование отчётов в PDF |

## Основные функции

| Роль | Возможности |
| --- | --- |
| Администратор | Управляет пользователями, тренерами и справочниками. Продаёт абонементы, регистрирует оплаты и приход клиентов. Составляет расписание по недельному шаблону, формирует отчёты и просматривает журнал действий. |
| Тренер | Ведёт расписание групповых и персональных тренировок, открывает время для записи, отмечает участников и просматривает статистику. |
| Клиент | Проверяет срок действия абонемента и остаток посещений. Записывается на занятия, отменяет записи, просматривает историю посещений и оплат. |

Главный тренер дополнительно ведёт секцию тяжёлой атлетики. В карточке спортсмена он отмечает посещаемость и вводит результаты рывка и толчка. По сумме двух упражнений, полу и весовой категории система определяет спортивный разряд.

## Архитектура приложения

```mermaid
flowchart TD
    A[Администратор] --> UI[Интерфейс PySide6]
    T[Тренер] --> UI
    C[Клиент] --> UI
    UI --> S[Сервисы приложения]
    S --> D[SQLAlchemy и Psycopg]
    S --> X[Отчёты PDF]
    D <--> PG[(PostgreSQL)]
    PG --- F[Функция calculate_rank]
```

## ER-диаграмма базы данных

В базе 18 таблиц и 28 внешних ключей. На схемах ниже связи сгруппированы по задачам. Повторяющиеся имена обозначают одни и те же таблицы. Полный перечень полей, ключей и ограничений приведён в [SQL-скрипте создания базы](database/database_structure.sql).

### Расписание и запись на занятия

```mermaid
erDiagram
    users ||--o| trainer_profiles : user_id
    trainer_profiles ||--o{ trainer_slots : trainer_id
    trainer_profiles ||--o{ personal_trainings : trainer_id
    trainer_slots ||--o{ personal_trainings : slot_id
    users ||--o{ personal_trainings : client_id
    group_types ||--o{ schedule_template_items : group_type_id
    trainer_profiles ||--o{ schedule_template_items : trainer_id
    halls ||--o{ schedule_template_items : hall_id
    halls ||--o{ group_sessions : hall_id
    group_types ||--o{ group_sessions : group_type_id
    trainer_profiles ||--o{ group_sessions : trainer_id
    group_sessions ||--o{ group_enrollments : group_session_id
    users ||--o{ group_enrollments : client_id
```

### Абонементы, посещения и оплаты

```mermaid
erDiagram
    users ||--o{ client_memberships : client_id
    membership_types ||--o{ client_memberships : membership_type_id
    client_memberships ||--o{ visits : client_membership_id
    users |o--o{ visits : registered_by
    users ||--o{ payments : client_id
    users |o--o{ payments : accepted_by
    client_memberships |o--o{ payments : client_membership_id
    personal_trainings |o--o{ payments : personal_training_id
    users |o--o{ audit_log : user_id
```

Каждая оплата относится к одному абонементу или одной персональной тренировке. Ограничение в таблице `payments` исключает одновременную оплату обоих видов услуг одной записью.

### Секция тяжёлой атлетики

```mermaid
erDiagram
    users ||--o| section_members : client_id
    users |o--o{ section_members : added_by
    section_members ||--o{ section_attendance : member_id
    users |o--o{ section_attendance : marked_by
    section_members ||--o{ section_records : member_id
    users |o--o{ section_records : created_by
    rank_standards {
        int id PK
        varchar gender
        varchar weight_class
        varchar rank_code
        int total_kg
    }
```

Функция `calculate_rank` выбирает подходящий норматив из `rank_standards`. Результат расчёта сохраняется в поле `section_records.rank_code`.

## Безопасность и целостность данных

- Приложение хранит хеши паролей bcrypt с индивидуальной солью.
- Параметры подключения загружаются из локального файла `.env`.
- Роль пользователя определяет доступные разделы приложения.
- SQLAlchemy передаёт значения в запросы через параметры.
- База данных проверяет уникальность записи клиента на групповое занятие и запрещает отрицательный остаток посещений.
- Журнал действий хранит сведения об операции, её авторе и времени выполнения.

### Проверки в PostgreSQL

| Триггер | Назначение |
| --- | --- |
| `trg_group_limit` | Проверяет наличие свободных мест в группе |
| `trg_slot_limit` | Контролирует число записей на одно время у тренера |
| `trg_payment_owner` | Сверяет клиента в платеже с владельцем абонемента или персональной тренировки |
| `trg_record_date` | Проверяет дату аттестации с учётом срока участия в секции и текущей даты |

## Структура проекта

| Файл или каталог | Назначение |
| --- | --- |
| [files/main.py](files/main.py) | Запуск приложения |
| [files/app/ui/](files/app/ui/) | Окна администратора, тренера и клиента |
| [files/app/services/](files/app/services/) | Правила записи, учёт посещений, расчёты и отчёты |
| [files/app/db/](files/app/db/) | Модели таблиц и подключение к PostgreSQL |
| [files/app/core/](files/app/core/) | Работа с паролями, константами и журналом действий |
| [files/app/resources/](files/app/resources/) | Логотип и значки интерфейса |
| [files/app/config.py](files/app/config.py) | Настройки приложения |
| [files/requirements.txt](files/requirements.txt) | Зависимости Python |
| [database/database_structure.sql](database/database_structure.sql) | Таблицы, ограничения, индексы, триггеры и функция расчёта разряда |
| [files/seed_all.py](files/seed_all.py) | Учебные пользователи, справочники, расписание и история операций |
| [.env.example](.env.example) | Шаблон подключения к PostgreSQL |

## Установка и настройка

Установите Python 3.13 и PostgreSQL 18. Откройте PowerShell в корневой папке проекта.

### 1. Подготовьте окружение

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r files/requirements.txt
```

### 2. Настройте подключение

```powershell
Copy-Item .env.example .env
```

Откройте `.env` и укажите пароль пользователя PostgreSQL в строке `DB_PASSWORD`. Если сервер работает на другом порту или под другим именем пользователя, замените соответствующие значения.

```ini
DB_HOST=localhost
DB_PORT=5432
DB_NAME=iron_house
DB_USER=postgres
DB_PASSWORD=
```

### 3. Создайте учебную базу

В pgAdmin создайте пустую базу `iron_house` с кодировкой UTF-8. Откройте для неё Query Tool, загрузите [database_structure.sql](database/database_structure.sql) и выполните файл целиком. Убедитесь, что в настройках подключения указана именно эта база.

### 4. Загрузите демонстрационные данные

Выполните один раз в корне проекта. Генератор создаст историю за год и расписание тренировок. Он работает только с пустой локальной базой.

```powershell
.\.venv\Scripts\python.exe files/seed_all.py
```

### 5. Запустите приложение

```powershell
.\.venv\Scripts\python.exe files/main.py
```

## Демонстрация

Для локальной демонстрации пароль каждого учебного пользователя совпадает с логином. Не используйте эти учётные записи в рабочей системе.

| Роль | Логин | Что посмотреть |
| --- | --- | --- |
| Администратор | `admin` | Регистрация прихода, конструктор расписания и отчёты |
| Главный тренер | `coach` | Журнал секции тяжёлой атлетики и результаты аттестаций |
| Тренер | `kornev` | Расписание, свободное время для записи и статистика |
| Клиент | `ivanov` | Абонемент, запись на занятия и история посещений |

Чтобы получить сводный отчёт, войдите как администратор, откройте «Отчёты», выберите период и нажмите «Сформировать отчёт» → «Все разделы (PDF)». Можно сохранить и отдельную вкладку. Доступны финансы, загрузка тренеров, востребованность занятий, посещаемость и данные по клиентам.
