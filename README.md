# Система регистрации участников фестиваля

## Назначение

Приложение для автоматизации подачи и обработки заявок на участие
в фестивалях. Участники регистрируются и подают заявки, организаторы
проверяют их и присваивают статус. Консольная версия (ПР2–ПР3) дополнена
веб-интерфейсом на Django (ПР5), страницы которого
формируются шаблонами Django (ПР6). На ПР7 данные перенесены из JSON в
реляционную базу SQLite, а веб-страницы получают их SQL-запросами.

## Используемые технологии

- Python 3;
- Django 5.2 – веб-фреймворк;
- SQLite, язык SQL и модуль `sqlite3` – хранение и выборка данных;
- Django Template Language (DTL) – шаблоны страниц;
- HTML5, CSS3 и Bootstrap 5.3 – разметка и оформление страниц;
- JavaScript – небольшое клиентское поведение интерфейса;
- pytest – автоматизированные тесты;
- flake8 – проверка качества кода.

## Целевая аудитория

- Участники фестиваля (артисты, волонтёры, гости).
- Организаторы и администраторы фестиваля.

## Предметная область

Организация и проведение массовых мероприятий (фестивалей).
Основные объекты: фестиваль, участник, заявка.

Правила подачи заявки:

- участнику должно быть не меньше 14 лет;
- заявку можно подать не позже даты проведения фестиваля;
- на фестивале должны быть свободные места (их занимают активные заявки –
  со статусами «Отправлена» и «Одобрена»);
- участник не может подать две активные заявки на один фестиваль;
- отменённая или отклонённая заявка не занимает место.

## Возможности

- просмотр фестивалей со свободными местами (сортировка по дате);
- поиск фестиваля по названию;
- отбор предстоящих фестивалей;
- добавление фестиваля;
- регистрация участника с проверкой email, телефона и даты рождения;
- поиск участника по имени или email;
- подача заявки с проверкой возможности участия;
- одобрение и отклонение заявки организатором;
- отмена заявки (заявка остаётся в списке со статусом «Отменена»);
- статистика заявок по статусам;
- сохранение данных в JSON между запусками (консольная версия);
- веб: список фестивалей с поиском по названию, поиск фестивалей со
  свободными местами на выбранную дату, список заявок с фильтром по
  статусу, страница статистики – данные из SQLite.

## Основные классы

### Festival – фестиваль (`models/festivals.py`)

Атрибуты: `id`, `name`, `festival_date`, `max_places`.

Методы:

- `is_registration_open(current_date)` – принимаются ли заявки на дату;
- `has_free_places(taken_places)` – остались ли свободные места;
- `validate_max_places()` – `@staticmethod`, проверка количества мест;
- `__str__()` – строковое представление.

### Participant – участник (`models/participants.py`)

Атрибуты: `id`, `name`, `email`, `phone`, `birth_date`.

Методы:

- `age_on(on_date)` – возраст участника на дату;
- `from_data(data)` – `@classmethod`, создание объекта из данных JSON;
- `__str__()` – строковое представление.

### Application – заявка (`models/applications.py`)

Атрибуты: `id`, `festival` (объект `Festival`), `participant`
(объект `Participant`), `status`.

Статус хранится в закрытом атрибуте `_status` и доступен только для чтения
через `@property status` (инкапсуляция). Изменить его можно только методами:

- `approve()` – одобрить;
- `reject()` – отклонить;
- `cancel()` – отменить;
- `is_active` – `@property`, занимает ли заявка место;
- `__str__()` – строковое представление.

## Взаимодействие объектов

```text
Application
├── festival    → Festival
├── participant → Participant
└── status
```

Заявка хранит ссылки на объекты фестиваля и участника, поэтому их данные
доступны напрямую: `application.festival.name`,
`application.participant.email`. Коллекции приложения:
`List[Festival]`, `List[Participant]`, `List[Application]`.

Функции работы с коллекциями остаются обычными функциями модулей:
`add_festival()`, `find_festivals()`, `find_festival_by_id()`,
`filter_upcoming_festivals()`, `sort_festivals()`, `add_participant()`,
`find_participants()`, `find_participant_by_id()`, `create_application()`,
`find_application_by_id()`, `change_application_status()`,
`cancel_application()`, `count_taken_places()`, `get_statistics()`.
Функция `check_application_possibility()` из ПР1 сохранена и используется
при создании заявки.

## Хранение данных

Данные хранятся в `data/festivals.json`, `data/participants.json`,
`data/applications.json`. При загрузке записи JSON преобразуются в объекты,
при сохранении – обратно в словари (модуль `storage.py`). В файле заявок
вместо объектов хранятся идентификаторы `festival_id` и `participant_id`;
при загрузке по ним восстанавливаются ссылки на объекты.

```json
{"id": 1, "festival_id": 1, "participant_id": 1, "status": "Одобрена"}
```

Отсутствующий или повреждённый файл и некорректные записи не приводят к
аварийному завершению программы.

## Веб-интерфейс (Django)

Django-проект `festival_site` (настройки, корневые маршруты) и три
Django-приложения:

| Приложение | Назначение |
|---|---|
| `homepage` | главная страница, обработчик 404, общие статические файлы |
| `festivals` | страницы фестивалей |
| `applications` | страницы заявок |

Отдельное приложение для участников пока не создаётся: работа с
пользователями (регистрация, вход) будет реализована вместе с
аутентификацией Django.

| URL | Имя маршрута | View-функция | Шаблон |
|---|---|---|---|
| `/` | `homepage:index` | `homepage.views.index()` | `homepage/index.html` |
| `/festivals/` | `festivals:list` | `festivals.views.festivals()` | `festivals/festival_list.html` |
| `/festivals/available/` | `festivals:available` | `festivals.views.available_festivals()` | `festivals/available.html` |
| `/festivals/<int:festival_id>/` | `festivals:detail` | `festivals.views.festival_detail()` | `festivals/festival_detail.html` |
| `/applications/` | `applications:list` | `applications.views.applications()` | `applications/application_list.html` |
| `/applications/statistics/` | `applications:statistics` | `applications.views.statistics()` | `applications/statistics.html` |
| `/applications/<int:application_id>/` | `applications:detail` | `applications.views.application_detail()` | `applications/application_detail.html` |

Если фестиваль или заявка с указанным идентификатором не найдены, шаблон
выводит сообщение «не найден(а)», а view-функция передаёт в `render()`
параметр `status=404`. Для адресов, которым не соответствует ни один
маршрут, настроен обработчик `handler404 = "homepage.views.page_not_found"`
(шаблон `homepage/404.html`, виден при `DEBUG = False`).

View-функции не формируют HTML: с ПР7 они выполняют SQL-запросы к базе
SQLite (см. раздел «База данных SQLite»), складывают результат в словарь
контекста и вызывают `render(request, "имя_шаблона.html", context)`.
Текстовые данные экранируются шаблонизатором автоматически.

## Шаблоны Django (ПР6)

### Базовый шаблон и наследование

`templates/base.html` (каталог шаблонов уровня проекта, подключён через
`TEMPLATES["DIRS"] = [BASE_DIR / "templates"]`) содержит общую структуру
страницы: `<head>`, Bootstrap, собственный CSS, шапку с логотипом,
навигацию, контейнер `<main>`, подвал и подключение JavaScript. Блоки:

```django
{% block title %}Фестивали{% endblock %}
{% block content %}{% endblock %}
```

Все страницы наследуют его: `{% extends "base.html" %}`.

### Включаемые шаблоны

| Шаблон | Назначение |
|---|---|
| `templates/includes/navigation.html` | навигация сайта |
| `festivals/includes/festival_card.html` | карточка фестиваля в списке |
| `applications/includes/application_status.html` | бейдж статуса заявки (в списке заявок, карточке заявки и на странице фестиваля) |

Подключение: `{% include "festivals/includes/festival_card.html" %}`.

### Контекст, циклы и условия

Например, список фестивалей получает `{"items": [...]}`, где для каждого
фестиваля SQL-запрос уже вычислил свободные места `free` и признак
`is_open`; шаблон перебирает их циклом
`{% for item in items %} ... {% empty %} ... {% endfor %}` и через
`{% if %} / {% elif %} / {% else %}` выбирает бейдж «завершён», «мест нет»
или «приём заявок». Статус заявки выводится по `application.is_active`.
Пустые коллекции обрабатываются через `{% empty %}`, отсутствие объекта –
через `{% if festival %}` / `{% if application %}`.

### Именованные URL и пространства имён

В `urls.py` приложений заданы `app_name` (`homepage`, `festivals`,
`applications`) и имена маршрутов (`index`, `list`, `detail`). Ссылки в
шаблонах формируются только через `{% url %}`:

```django
{% url 'festivals:list' %}
{% url 'festivals:detail' item.festival.id %}
{% url 'applications:detail' application.id %}
```

### Фильтры

- `{{ items|length }}`, `{{ applications|length }}` – количество элементов;
- `{{ item.name|default:"Без названия" }}`,
  `{{ application.phone|default:"телефон не указан" }}` – значение по умолчанию;
- `{{ application.festival_name|truncatechars:40 }}` – сокращение длинного названия;
- `{{ application.email|lower }}` – нижний регистр.

Даты из SQLite приходят строками `YYYY-MM-DD`, поэтому в формат `ДД.ММ.ГГГГ`
их переводит сам запрос: `strftime('%d.%m.%Y', festival_date)`.

Фильтры только форматируют вывод, бизнес-логика остаётся в Python.

### Статические файлы

Каталог `homepage/static/homepage/`:

- `css/style.css` – собственные стили: шапка, навигация, карточки
  фестивалей (`.festival-card`, `.festival-card-closed`), статусы заявок
  (`.application-status-*`), подвал;
- `js/main.js` – выводит текущий год в подвале и подсвечивает пункт меню
  текущего раздела;
- `img/logo.png` – логотип в шапке.

Подключение в `base.html`: `{% load static %}` и
`{% static 'homepage/css/style.css' %}`.

Веб-интерфейс только отображает данные; Django ORM и формы ещё не
используются. Добавление фестивалей, регистрация участников, подача,
одобрение и отмена заявок доступны в консольной версии (JSON) и появятся
в вебе вместе с формами Django.

## База данных SQLite (ПР7)

### Текущий этап разработки

На ПР7 данные проекта перенесены из JSON в базу данных SQLite:

- создана база данных `data/festivals.sqlite`;
- таблицы созданы командами из `sql/schema.sql`;
- данные перенесены из JSON скриптом `db/import_json.py`;
- SQL-запросы сохранены с комментариями в `sql/queries.sql` (17 запросов);
- Django-представления получают данные из SQLite через модуль `sqlite3`;
- страницы фестивалей, поиска фестивалей со свободными местами, заявок и
  статистики работают с базой данных.

JSON-хранилище ПР2–ПР6 (`storage.py`, `data/*.json`) сохранено: им
пользуется консольная версия, а JSON-файлы – исходные данные для импорта.
Django ORM будет подключена на следующих практических работах.

### Структура базы данных

```text
festivals (1) ──< applications >── (1) participants
```

Таблица `festivals` – фестивали:

| Поле | Тип | Назначение |
|---|---|---|
| `id` | INTEGER | идентификатор, первичный ключ |
| `name` | TEXT NOT NULL | название |
| `festival_date` | TEXT NOT NULL | дата проведения, `YYYY-MM-DD` |
| `max_places` | INTEGER NOT NULL, `CHECK (max_places > 0)` | количество мест |

Таблица `participants` – участники:

| Поле | Тип | Назначение |
|---|---|---|
| `id` | INTEGER | идентификатор, первичный ключ |
| `name` | TEXT NOT NULL | имя |
| `email` | TEXT NOT NULL UNIQUE | электронная почта |
| `phone` | TEXT | телефон, может отсутствовать (NULL) |
| `birth_date` | TEXT NOT NULL | дата рождения, `YYYY-MM-DD` |

Таблица `applications` – заявки:

| Поле | Тип | Назначение |
|---|---|---|
| `id` | INTEGER | идентификатор, первичный ключ |
| `festival_id` | INTEGER NOT NULL | внешний ключ → `festivals.id` |
| `participant_id` | INTEGER NOT NULL | внешний ключ → `participants.id` |
| `status` | TEXT NOT NULL DEFAULT 'Отправлена' | статус: `Отправлена`, `Одобрена`, `Отклонена`, `Отменена` (`CHECK`) |

Один фестиваль и один участник могут иметь много заявок; каждая заявка
относится к одному фестивалю и одному участнику. Активные заявки
(`Отправлена`, `Одобрена`) занимают место на фестивале.

### Создание базы и перенос данных

```text
python -m db.import_json
```

Скрипт выполняет `sql/schema.sql` (`CREATE TABLE IF NOT EXISTS`), очищает
таблицы и заполняет их из `data/festivals.json`, `data/participants.json`,
`data/applications.json` методом `executemany()` с параметрами `?`. Сначала
переносятся фестивали и участники, затем заявки, которые на них ссылаются.
При ошибке выполняется `rollback()`, при успехе – `commit()`. Скрипт можно
запускать повторно.

Модуль `db/database.py`:

- `get_connection()` – `sqlite3.connect()` и `PRAGMA foreign_keys = ON`;
- `create_schema()` – выполнение `sql/schema.sql`;
- `fetch_all()`, `fetch_one()` – выполнение `SELECT` с параметрами `?`,
  строки возвращаются как `sqlite3.Row` (`conn.row_factory = sqlite3.Row`),
  поэтому к полям обращаются по именам: `row["name"]`, `{{ item.name }}`.

### SQL-запросы (`sql/queries.sql`)

| № | Вид | Назначение | Где используется |
|---|---|---|---|
| 1 | список | фестивали по дате | `/festivals/` |
| 2 | список | участники по имени | – |
| 3 | список, `LIMIT/OFFSET` | три ближайших фестиваля | `/` |
| 4 | `WHERE ... LIKE` | поиск фестиваля по названию | `/festivals/?q=` |
| 5 | `WHERE` | заявки с выбранным статусом | `/applications/?status=` |
| 6 | `WHERE ... IS NULL` | участники без телефона | – |
| 7 | `WHERE ... BETWEEN` | фестивали в интервале дат | – |
| 8 | `JOIN` | заявки с фестивалем и участником | `/applications/` |
| 9 | `JOIN` | карточка заявки | `/applications/<id>/` |
| 10 | `JOIN` | участники фестиваля | `/festivals/<id>/` |
| 11 | `COUNT` | количество активных заявок | `/applications/statistics/` |
| 12 | `COUNT, SUM, AVG, MIN, MAX` | сводка по фестивалям | `/applications/statistics/` |
| 13 | `GROUP BY` | заявки по статусам | `/applications/`, статистика |
| 14 | `LEFT JOIN + GROUP BY` | занятые и свободные места | `/festivals/`, статистика |
| 15 | `GROUP BY + HAVING` | фестивали со свободными местами на дату | `/festivals/available/` |
| 16 | `GROUP BY + HAVING` | популярные фестивали | `/applications/statistics/` |
| 17 | `LEFT JOIN + GROUP BY` | активность участников | `/applications/statistics/` |

Значения от пользователя (название, статус, дата, число мест, порог) и
текущая дата передаются только параметрами `?`, например:

```python
fetch_all(AVAILABLE_SQL, (*ACTIVE_STATUSES, selected_date, places))
```

Проверить запросы вручную можно в SQLite CLI (`sqlite3 data/festivals.sqlite`)
или в расширении SQLite Viewer для VS Code.

### Страницы с данными из SQLite

- `/` – ближайшие фестивали;
- `/festivals/` – фестивали со свободными местами, поиск по названию,
  ссылка «Найти фестиваль со свободными местами»;
- `/festivals/available/` – форма: дата и нужное число мест, результат –
  фестивали, куда на эту дату ещё можно подать заявку;
- `/festivals/<id>/` – карточка фестиваля и заявки на него;
- `/applications/` – заявки с фильтром по статусу и количеством по статусам;
- `/applications/<id>/` – карточка заявки;
- `/applications/statistics/` – статистика (пункт меню «Статистика»).

Навигация: Главная | Фестивали | Заявки | Статистика – ссылки через
`{% url %}`.

## Структура проекта

```text
festival_registration/
├── README.md
├── requirements.txt
├── manage.py          – управление Django-проектом
├── main.py            – консольная версия: меню и сценарии
├── storage.py         – загрузка и сохранение: JSON <-> объекты
├── db/                – слой базы данных SQLite (ПР7)
│   ├── __init__.py
│   ├── database.py      – подключение, PRAGMA foreign_keys, выборки
│   └── import_json.py   – перенос данных из JSON в SQLite
├── sql/
│   ├── schema.sql       – создание таблиц
│   └── queries.sql      – SQL-запросы проекта
├── validators.py      – проверка email, телефона, даты рождения (из ПР1)
├── utils.py           – безопасный ввод и вспомогательные функции
├── festival_site/     – настройки Django-проекта
│   ├── settings.py
│   ├── urls.py          – корневые маршруты и handler404
│   ├── asgi.py
│   └── wsgi.py
├── templates/         – шаблоны уровня проекта
│   ├── base.html        – базовый шаблон
│   └── includes/
│       └── navigation.html
├── homepage/          – Django-приложение: главная, 404, статика
│   ├── static/homepage/
│   │   ├── css/style.css
│   │   ├── js/main.js
│   │   └── img/logo.png
│   ├── templates/homepage/
│   │   ├── index.html
│   │   └── 404.html
│   ├── urls.py
│   └── views.py
├── festivals/         – Django-приложение: страницы фестивалей
│   ├── templates/festivals/
│   │   ├── festival_list.html
│   │   ├── festival_detail.html
│   │   ├── available.html
│   │   └── includes/festival_card.html
│   ├── urls.py
│   └── views.py
├── applications/      – Django-приложение: страницы заявок
│   ├── templates/applications/
│   │   ├── application_list.html
│   │   ├── application_detail.html
│   │   ├── statistics.html
│   │   └── includes/application_status.html
│   ├── urls.py
│   └── views.py
├── models/            – классы предметной области (ПР3)
│   ├── __init__.py
│   ├── festivals.py     – класс Festival и функции фестивалей
│   ├── participants.py  – класс Participant и функции участников
│   └── applications.py  – класс Application и функции заявок
├── data/
│   ├── festivals.json
│   ├── participants.json
│   ├── applications.json
│   └── festivals.sqlite – база данных SQLite (ПР7)
└── tests/
    ├── test_festivals.py
    ├── test_participants.py
    ├── test_applications.py
    ├── test_storage.py
    ├── test_validators.py
    ├── test_database.py – схема, импорт, ключи, параметры
    └── test_web.py      – страницы Django с данными из SQLite
```

## Запуск

Установка зависимостей:

```text
pip install -r requirements.txt
```

Веб-версия:

```text
python -m db.import_json
python manage.py migrate
python manage.py runserver
```

Команда `python -m db.import_json` нужна, если файла
`data/festivals.sqlite` нет или его нужно пересоздать из JSON.

После запуска открыть в браузере http://127.0.0.1:8000/

Консольная версия:

```text
python main.py
```

## Тестирование

```text
pytest -v
```

Тесты проверяют создание объектов и их атрибуты, методы классов, строковое
представление, операции с коллекциями, связь заявки с фестивалем и
участником, правила подачи заявки и преобразование JSON <-> объекты.
С ПР7 добавлены тесты базы данных (создание таблиц, внешние ключи,
ограничения CHECK, повторный импорт, параметры `?`) и тесты страниц Django
на временной копии базы.

## Проверка качества кода

```text
flake8 . --extend-exclude=venv
```

## План развития

- перенос сущностей в модели Django ORM;
- формы подачи и обработки заявок в веб-интерфейсе;
- регистрация и вход пользователей;
- разработка API;
- контейнеризация (Docker) и CI/CD.
