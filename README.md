# Система регистрации участников фестиваля

## Назначение

Приложение для автоматизации подачи и обработки заявок на участие
в фестивалях. Участники регистрируются и подают заявки, организаторы
проверяют их и присваивают статус. Консольная версия (ПР2–ПР3) дополнена
веб-интерфейсом на Django (ПР5), страницы которого
формируются шаблонами Django (ПР6). На ПР7 данные перенесены из JSON в
реляционную базу SQLite и получались SQL-запросами, на ПР9 сущности описаны
моделями Django, а веб-страницы получают данные через Django ORM. На ПР10
настроена административная панель Django, добавлены вычисляемое поле,
URL-идентификатор фестиваля, менеджер заявок и контекстный процессор. На
ПР11 добавлены формы Django: фильтрация заявок, регистрация участника,
создание и редактирование фестивалей и заявок, отмена через POST и
загрузка изображений. На ПР13 функциональные представления переведены на
классовые (CBV), добавлены пагинация списка заявок, дополнительный
контекст и примесь `DataMixin` для заголовков страниц.

## Используемые технологии

- Python 3;
- Django 5.2 – веб-фреймворк;
- Django ORM, модели и миграции – доступ к данным (ПР9);
- Django Admin – административная панель с настройкой списков, поиска,
  фильтров и встроенных форм (ПР10);
- Django Forms (`Form`, `ModelForm`) – ввод, фильтрация и валидация
  данных (ПР11);
- Django CBV (`TemplateView`, `ListView`, `DetailView`, `CreateView`,
  `UpdateView`, `FormView`) – классовые представления и пагинация (ПР13);
- Pillow – обработка загружаемых изображений (ПР11);
- SQLite – СУБД (`db.sqlite3` – база Django, `data/festivals.sqlite` –
  база ПР7, источник для переноса);
- язык SQL и модуль `sqlite3` – SQL-слой ПР7;
- Django Debug Toolbar – просмотр SQL-запросов ORM при разработке;
- Django Template Language (DTL) – шаблоны страниц;
- HTML5, CSS3 и Bootstrap 5.3 – разметка и оформление страниц;
- JavaScript – небольшое клиентское поведение интерфейса;
- pytest и pytest-django – автоматизированные тесты;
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
  свободными местами на выбранную дату, список заявок с поиском,
  фильтрами, сортировкой и постраничным выводом, страница статистики –
  данные через Django ORM;
- администрирование фестивалей, участников и заявок в `/admin/`:
  вычисляемые столбцы, поиск, фильтры, встроенные заявки в карточках,
  массовые действия и переход на страницу объекта сайта;
- веб-формы: фильтр заявок, поиск свободных фестивалей, регистрация
  участника, создание и редактирование фестиваля и заявки, отмена заявки
  POST-запросом, загрузка афиши фестиваля;
- классовые представления: главная страница, списки, карточки, создание
  и редактирование объектов, постраничный вывод заявок с сохранением
  фильтров и сортировки, единые заголовки страниц через `DataMixin`.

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

Django-проект `festival_site` (настройки, корневые маршруты) и четыре
Django-приложения:

| Приложение | Назначение |
|---|---|
| `homepage` | главная страница, обработчик 404, общие статические файлы |
| `festivals` | модель `Festival`, страницы фестивалей |
| `participants` | модель `Participant` (ПР9), страниц пока нет |
| `applications` | модель `Application`, страницы заявок и статистики |

`Participant` – участник предметной области, а не модель аутентификации
Django: регистрация и вход будут реализованы позже.

| URL | Имя маршрута | View-функция | Шаблон |
|---|---|---|---|
| `/` | `homepage:index` | `homepage.views.index()` | `homepage/index.html` |
| `/festivals/` | `festivals:list` | `festivals.views.festivals()` | `festivals/festival_list.html` |
| `/festivals/available/` | `festivals:available` | `festivals.views.available_festivals()` | `festivals/available.html` |
| `/festivals/create/` | `festivals:create` | `festivals.views.festival_create()` | `festivals/festival_form.html` |
| `/festivals/<slug:slug>/edit/` | `festivals:update` | `festivals.views.festival_update()` | `festivals/festival_form.html` |
| `/festivals/<slug:slug>/` | `festivals:detail` | `festivals.views.festival_detail()` | `festivals/festival_detail.html` |
| `/participants/register/` | `participants:register` | `participants.views.register()` | `participants/participant_form.html` |
| `/applications/` | `applications:list` | `applications.views.applications()` | `applications/application_list.html` |
| `/applications/create/` | `applications:create` | `applications.views.application_create()` | `applications/application_form.html` |
| `/applications/<int:application_id>/edit/` | `applications:update` | `applications.views.application_update()` | `applications/application_form.html` |
| `/applications/<int:application_id>/cancel/` | `applications:cancel` | `applications.views.application_cancel()` | — (POST, редирект) |
| `/applications/statistics/` | `applications:statistics` | `applications.views.statistics()` | `applications/statistics.html` |
| `/applications/<int:application_id>/` | `applications:detail` | `applications.views.application_detail()` | `applications/application_detail.html` |

Если фестиваль или заявка с указанным идентификатором не найдены,
`get_object_or_404()` возвращает ответ 404. Для таких ответов и адресов без
маршрута настроен обработчик `handler404 = "homepage.views.page_not_found"`
(шаблон `homepage/404.html`, виден при `DEBUG = False`; при `DEBUG = True`
Django показывает отладочную страницу 404).

View-функции не формируют HTML: с ПР9 они получают данные через Django ORM
(см. раздел «Django ORM (ПР9)»), складывают результат в словарь контекста и
вызывают `render(request, "имя_шаблона.html", context)`.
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
фестиваля ORM-запрос (`annotate()`) уже вычислил свободные места `free` и
признак `is_open`; шаблон перебирает их циклом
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
- `{{ festival.festival_date|date:"d.m.Y" }}` – формат даты (поле `DateField`);
- `{{ item.name|default:"Без названия" }}`,
  `{{ application.participant.phone|default:"телефон не указан" }}` – значение по умолчанию;
- `{{ application.festival_name|truncatechars:40 }}` – сокращение длинного названия;
- `{{ application.participant.email|lower }}` – нижний регистр;
- `{{ summary.avg_places|floatformat:1 }}` – округление числа.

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

Веб-интерфейс получает данные через Django ORM, ввод и фильтрация
выполняются формами Django (ПР11), а страницы описаны классовыми
представлениями (ПР13). Добавление фестивалей, регистрация участников,
подача, редактирование и отмена заявок доступны и в веб-версии.

## Django ORM (ПР9)

### Текущий этап разработки

На ПР9 слой доступа к данным веб-приложения переведён с SQL-запросов
(`sqlite3`) на Django ORM:

- сущности описаны моделями Django `Festival`, `Participant`, `Application`;
- связи «многие к одному» – `ForeignKey` в модели `Application`;
- структура базы создаётся миграциями (`*/migrations/0001_initial.py`);
- данные перенесены из базы ПР7 `data/festivals.sqlite` в базу Django
  `db.sqlite3` скриптом `db/import_sqlite_to_orm.py` с сохранением
  идентификаторов и связей;
- все представления получают данные через ORM, SQL и `sqlite3` в них нет;
- список заявок получил поиск, фильтры, сортировку и пагинацию.

Выбрана стратегия «таблицы, управляемые Django, + перенос данных»: база ПР7
не изменяется и остаётся источником, Django работает с `db.sqlite3`
(`DATABASES` в `settings.py` не менялся). Файлы SQL-слоя ПР7
(`sql/*.sql`, `db/database.py`, `db/import_json.py`) сохранены как
предыдущая реализация, представления их больше не используют.

### Модели и связи

```text
Festival (1) ──< Application >── (1) Participant
       festival.applications          participant.applications
```

`Festival` – `festivals/models.py`:

| Поле | Тип | Параметры |
|---|---|---|
| `id` | BigAutoField | первичный ключ, создаётся Django |
| `name` | CharField | `max_length=200` |
| `festival_date` | DateField | дата, а не строка |
| `max_places` | PositiveIntegerField | только неотрицательные числа |
| `is_large` | GeneratedField | вычисляется базой: `max_places >= 100` (ПР10) |
| `slug` | SlugField | `unique=True`, `editable=False`, заполняется автоматически (ПР10) |

Метод `is_registration_open(on_date)`, `get_absolute_url()` (адрес страницы по
`slug`), `Meta.ordering = ["festival_date", "pk"]`.

`Participant` – `participants/models.py`:

| Поле | Тип | Параметры |
|---|---|---|
| `name` | CharField | `max_length=200` |
| `email` | EmailField | `unique=True` |
| `phone` | CharField | `max_length=20`, `blank=True`, `default=""` – необязателен |
| `birth_date` | DateField | |

`Application` – `applications/models.py`:

| Поле | Тип | Параметры |
|---|---|---|
| `festival` | ForeignKey → `Festival` | `on_delete=PROTECT`, `related_name="applications"` |
| `participant` | ForeignKey → `Participant` | `on_delete=PROTECT`, `related_name="applications"` |
| `status` | CharField | `choices=Application.Status`, `default="Отправлена"` |

`PROTECT` запрещает удалить фестиваль или участника, у которых есть заявки
(история заявок не теряется). В базе поля `festival` и `participant`
хранятся столбцами `festival_id` и `participant_id`. Свойство `is_active`
(заявка занимает место), методы `approve()`, `reject()`, `cancel()`
(`save(update_fields=["status"])`). С ПР10 у модели собственный менеджер
`ApplicationQuerySet` с методами `active()`, `cancelled()`, `for_date()` и
`for_festival()`. Модели зарегистрированы в административной панели
(`admin.py`, см. раздел «Административная панель (ПР10)»).

### Миграции и перенос данных

```text
python manage.py makemigrations     # создать файлы миграций по моделям
python manage.py migrate            # применить их к db.sqlite3
python manage.py showmigrations     # проверить: [X] – применена
python manage.py sqlmigrate applications 0001   # посмотреть SQL миграции
python db/inspect_source_db.py      # изучить базу ПР7 (только чтение)
python db/import_sqlite_to_orm.py   # перенести данные в модели ORM
```

Скрипт переноса читает таблицы `data/festivals.sqlite`, преобразует даты
`YYYY-MM-DD` в `date`, создаёт записи через `update_or_create(pk=...)`
внутри `transaction.atomic()` в порядке «фестивали и участники → заявки» и
выводит количество записей (4 фестиваля, 3 участника, 5 заявок). Повторный
запуск обновляет те же записи, а не дублирует их.

`db.sqlite3` не хранится в Git (`.gitignore`): после клонирования база
создаётся миграциями и заполняется скриптом переноса.

### ORM-запросы проекта

| Вид | ORM-выражение | Где |
|---|---|---|
| набор объектов | `Festival.objects.order_by("name")`, `Participant.objects.order_by("name")` | формы фильтров заявок |
| один объект | `get_object_or_404(festivals_with_places(today), slug=slug)` | `/festivals/<slug>/` |
| один объект + связи | `get_object_or_404(Application.objects.select_related("festival", "participant"), pk=...)` | `/applications/<id>/` |
| фильтр по одному полю | `.filter(status=status)` | `/applications/?status=` |
| фильтр по нескольким условиям | `.filter(festival_date__gte=on_date, free__gte=places)` | `/festivals/available/` |
| фильтр по связанной модели | `.filter(festival__festival_date__gte=on_date)` | `/applications/?date_from=` |
| фильтр по внешним ключам | `.filter(festival_id=...)`, `.filter(participant_id=...)` | `/applications/` |
| `exclude()` | `Application.objects.exclude(status__in=[...]).count()` – кроме отменённых и отклонённых | `/` |
| поиск по строке | `.filter(name__icontains=query)` | `/festivals/?q=` |
| поиск по нескольким полям | `Q(participant__name__icontains=q) \| Q(participant__email__icontains=q) \| Q(festival__name__icontains=q)` | `/applications/?q=` |
| сортировка | `order_by(*SORT_FIELDS[sort])` – словарь допустимых полей, в т.ч. `festival__name`, `-id` | `/applications/?sort=` |
| обратная связь | `festival.applications.select_related("participant").order_by("participant__name")` | `/festivals/<id>/` |
| `annotate()` + `F()` + `values()` | `annotate(festival_name=F("festival__name"), ...).values(...)` | `/applications/` |
| `annotate()` с условным `Count` | `Count("applications", filter=Q(applications__status__in=ACTIVE))`, `free=F("max_places") - F("taken")` | `/festivals/`, статистика |
| `aggregate()` | `Festival.objects.aggregate(Count, Sum, Avg, Min, Max)` | статистика |
| группировка | `Application.objects.values("status").annotate(applications_count=Count("id"))` | `/applications/`, статистика |
| `count()` | `Application.objects.active().count()` | статистика, главная |
| методы менеджера | `Application.objects.active()`, `.cancelled()`, `.for_date()`, `.for_festival()` | представления, тесты |
| срез (LIMIT) | `Festival.objects.filter(festival_date__gte=today).order_by("festival_date")[:3]` | `/` |
| пагинация | `ListView.paginate_by = 3`, в шаблоне `page_obj` и `{% querystring page=... %}` | `/applications/` |

`Count(..., filter=Q(...))` считает только активные заявки и сохраняет в
выборке фестивали и участников без заявок (значение 0) – аналог `LEFT JOIN`
из ПР7. Ограничение SQLite: `icontains` не учитывает регистр только для
латиницы, поэтому «джаз» находит «Зимний джазовый фестиваль», а «ДЖАЗ» – нет.

### Список заявок: фильтры, сортировка, пагинация

`/applications/` принимает GET-параметры: `q` (поиск), `status` (статус или
`active`), `festival`, `participant` (идентификаторы), `date_from` (фестивали
не раньше даты), `sort` (`id`, `new`, `date`, `festival`, `participant`,
`status`), `page`. Некорректные значения не приводят к ошибке: неверная
дата выводит предупреждение, нечисловые идентификаторы и неизвестная
сортировка игнорируются, неверный номер страницы даёт первую страницу.
Фильтры и сортировка применяются в `get_queryset()` класса
`ApplicationListView`, затем `ListView` разбивает результат на страницы
(`paginate_by = 3`). Ссылки страниц формируются тегом
`{% querystring page=... %}`, поэтому фильтры и сортировка сохраняются
при переходе.

### Django Debug Toolbar

При `DEBUG = True` (кроме запуска тестов) подключается панель Django Debug
Toolbar: на вкладке SQL видны запросы, которые сформировал ORM, в том числе
`JOIN` от `select_related()`.

## Административная панель (ПР10)

### Вход и локализация

Панель доступна по адресу `/admin/` (`festival_site/urls.py`).
Суперпользователь создаётся командой:

```text
python manage.py createsuperuser
```

Язык интерфейса – русский (`LANGUAGE_CODE = "ru-RU"`), часовой пояс –
`Europe/Moscow`. У приложений, моделей и полей заданы `verbose_name` и
`verbose_name_plural`, поэтому в админке русские названия разделов,
столбцов и кнопок.

### Настройка `ModelAdmin`

| Модель | `list_display` | Поиск (`search_fields`) | Фильтры (`list_filter`) |
|---|---|---|---|
| `Festival` | `id`, `name`, `festival_date`, `max_places`, `is_large`, `active_applications_count`, `free_places`, `site_link` | `name` | `festival_date`, `is_large` |
| `Participant` | `id`, `name`, `email`, `phone`, `birth_date`, `active_applications_count` | `name`, `email` | `birth_date` |
| `Application` | `id`, `festival`, `participant`, `festival_date`, `status`, `is_active` | `festival__name`, `participant__name`, `participant__email` | `status`, `festival`, `festival__festival_date` |

Дополнительно для всех моделей настроены `list_display_links` (какая
колонка ведёт в карточку), `ordering` (сортировка по умолчанию),
`list_per_page = 20` (пагинация списка) и `readonly_fields` (`id`, а у
фестиваля ещё `is_large` и `slug`). У `Festival` и `Participant` задан
`date_hierarchy` (навигация по датам над списком), у `Application` –
`date_hierarchy = "festival__festival_date"` (дата связанного фестиваля),
`list_editable = ("status",)` (смена статуса прямо в списке),
`autocomplete_fields` (выбор фестиваля и участника с поиском) и
`list_select_related` (связанные объекты загружаются одним запросом).

### Связанные объекты в карточке (`TabularInline`)

В карточке фестиваля показаны его заявки (участник и статус), в карточке
участника – его заявки (фестиваль и статус). Формы встроены через
`admin.TabularInline` с `extra = 0`, `can_delete = False` и
`show_change_link = True`: заявки не теряются при редактировании
фестиваля или участника, а ссылка открывает карточку заявки.

### Вычисляемые столбцы

`FestivalAdmin.get_queryset()` добавляет `Count("applications",
filter=Q(applications__status__in=Application.ACTIVE_STATUSES))` и
`free = F("max_places") - active_count`; `ParticipantAdmin` считает число
активных заявок участника. Значения выводятся методами с
`@admin.display(description=..., ordering=...)`, поэтому по столбцам можно
сортировать, а лишних запросов нет. Отменённые заявки место не занимают –
то же правило, что и на сайте.

### Массовые действия

У заявок доступны действия `approve_applications` («Одобрить выбранные
заявки»), `cancel_applications` («Отменить выбранные заявки») и
`restore_applications` («Вернуть выбранные заявки в работу»). Первые два
вызывают методы модели `approve()`/`cancel()` и обновляют только поле
`status`, третье – `QuerySet.update()`. После выполнения выводится
сообщение с количеством изменённых записей.

### Вычисляемое поле и slug

`Festival.is_large` – `GeneratedField` (`db_persist=True`): значение
`max_places >= 100` вычисляет сама СУБД и пересчитывает при изменении
`max_places`. `Festival.slug` формируется в `save()` транслитерацией
названия (`unidecode` + `slugify`) с добавлением `pk`; существующие записи
заполнены миграцией данных
`festivals/migrations/0003_populate_festival_slugs.py`, затем на поле
добавлено ограничение `unique=True`. Метод `get_absolute_url()` возвращает
`/festivals/<slug>/`, маршрут использует конвертер `<slug:slug>`.

### Контекстный процессор

`homepage/context_processors.py::site_context` передаёт во все шаблоны
название сайта и количество фестивалей и заявок. Для страниц `/admin/` и
`/__debug__/` счётчики не запрашиваются, чтобы не нагружать админку
лишними запросами. Процессор подключён в `TEMPLATES["OPTIONS"]
["context_processors"]`.

## Формы Django (ПР11)

### Классы форм

| Форма | База | Поля | Проверка |
|---|---|---|---|
| `ApplicationFilterForm` | `forms.Form` | `q`, `festival`, `participant`, `status`, `date_from`, `sort` | длина поиска ≥ 2 символов, корректная дата, допустимые статус и сортировка |
| `AvailableFestivalsForm` | `forms.Form` | `date`, `places` | дата обязательна, число мест ≥ 1 |
| `FestivalForm` | `ModelForm` | `name`, `festival_date`, `max_places`, `image` | непустое название, мест ≥ 1 и не меньше занятых |
| `ParticipantForm` | `ModelForm` | `name`, `email`, `phone`, `birth_date` | возраст ≥ 14 лет, формат телефона, уникальный email |
| `ApplicationForm` | `ModelForm` | `festival`, `participant` | возраст, дедлайн, свободные места, повторная активная заявка |

Формы лежат в `applications/forms.py`, `festivals/forms.py` и
`participants/forms.py`; представления только вызывают `is_valid()` и
`save()`, правила валидации не дублируются в шаблонах и view-функциях.

### Фильтрация списка заявок

`ApplicationFilterForm` разбирает GET-параметры списка. View применяет
только прошедшие проверку значения: поиск по имени, email и фестивалю
(`Q`-условие), статус, выбранные фестиваль и участника, дату и
сортировку. Если одно поле заполнено неверно, остальные фильтры
продолжают работать, а ошибка выводится под полем. Ссылки пагинации
сохраняют GET-параметры через `{% querystring %}`.

`AvailableFestivalsForm` заменил ручной разбор `request.GET` на странице
`/festivals/available/`: дата обязательна, число мест проверяется как
целое ≥ 1, ошибки выводятся рядом с полями.

### Создание и редактирование

- `FestivalForm` используется на `/festivals/create/` и
  `/festivals/<slug>/edit/`. Форма принимает `request.POST` и
  `request.FILES`, шаблон содержит
  `enctype="multipart/form-data"`. При создании дата подставляется из
  `initial`, при редактировании передаётся `instance`.
- `ParticipantForm` доступна на `/participants/register/`. После
  успешной регистрации пользователь переходит к форме заявки с уже
  выбранным участником.
- `ApplicationForm` используется на `/applications/create/` и
  `/applications/<id>/edit/`. Начальные значения фестиваля и участника
  берутся из GET-параметров (`?festival=1`, `?participant=2`), при
  редактировании — из `instance`. Поле `status` в форму не включено:
  новая заявка получает «Отправлена», статусы меняет организатор в
  админке.

### Бизнес-правила в формах

`ApplicationForm.clean()` проверяет:

- участнику не меньше 14 лет на текущую дату;
- регистрация на фестиваль ещё не закончилась;
- у фестиваля есть свободные места (учитываются только активные заявки);
- у участника нет другой активной заявки на этот фестиваль.

При редактировании собственная заявка исключается из подсчёта
(`exclude(pk=self.instance.pk)`), поэтому сохранение без изменений не
даёт ложных ошибок. `FestivalForm.clean_max_places()` не разрешает
уменьшить вместимость ниже числа уже занятых мест.

### Отмена заявки через POST

Отмена реализована представлением `application_cancel()` с
`@require_POST`: GET-запрос возвращает 405, повторная отмена уже
отменённой заявки — 404. Запись не удаляется, вызывается
`Application.cancel()`, после чего статус меняется на «Отменена» и место
на фестивале освобождается. В карточке заявки кнопка отмены — это форма
с `{% csrf_token %}`, а не ссылка.

### Изображения фестивалей

В модель `Festival` добавлено необязательное поле
`image = ImageField(upload_to="festivals/")`, миграция
`festivals/0006_festival_image.py`. В `settings.py` заданы `MEDIA_URL`
и `MEDIA_ROOT = BASE_DIR / "media"`, в корневом `urls.py` при `DEBUG`
подключена раздача медиафайлов. Загруженный файл сохраняется в
`media/festivals/`, в базе хранится путь; афиша выводится в карточке
фестиваля и на его странице. Каталог `media/` исключён из Git.

### Оформление и ошибки

Общий партиал `templates/includes/form_fields.html` выводит подпись,
поле, `help_text`, ошибки отдельного поля и `non_field_errors`. Поля
получают Bootstrap-классы через `widgets`, даты используют
`<input type="date">`, изображение — `ClearableFileInput`. Сообщения
об успешном сохранении выводятся через `django.contrib.messages`.

### Маршруты

| URL | Имя | Назначение |
|---|---|---|
| `/festivals/create/` | `festivals:create` | создание фестиваля |
| `/festivals/<slug>/edit/` | `festivals:update` | редактирование фестиваля |
| `/participants/register/` | `participants:register` | регистрация участника |
| `/applications/create/` | `applications:create` | подача заявки |
| `/applications/<id>/edit/` | `applications:update` | редактирование заявки |
| `/applications/<id>/cancel/` | `applications:cancel` | отмена заявки (POST) |

## Классовые представления (ПР13)

### Примесь `DataMixin`

Общая примесь находится в `festival_site/utils.py` и подключается первой
в списке наследования, например
`class ApplicationListView(DataMixin, ListView)`. Она:

- хранит `title_page` – заголовок страницы, который попадает в контекст
  как `title`; `base.html` выводит его в `<title>` и заголовок `<h1>`;
- задаёт `paginate_by = 3` – размер страницы для классов-списков;
- поддерживает `extra_context` и метод `get_mixin_context()`, который
  добавляет заголовок и вычисленные значения в контекст;
- копирует `extra_context` в `__init__`, чтобы представления не изменяли
  общий словарь друг друга.

### Представления

| URL | Класс | Базовый класс | Особенности |
|---|---|---|---|
| `/` | `HomePageView` | `TemplateView` | `get_context_data()`: три ближайших фестиваля, число активных заявок |
| `/festivals/` | `FestivalListView` | `ListView` | `get_queryset()`: места, поиск по названию; `query` в контексте |
| `/festivals/available/` | `AvailableFestivalsView` | `FormView` | форма из GET-параметров, результаты поиска в `get_context_data()` |
| `/festivals/<slug>/` | `FestivalDetailView` | `DetailView` | выборка с `taken`/`free`, заявки фестиваля, `can_apply` |
| `/festivals/create/` | `FestivalCreateView` | `CreateView` | `get_initial()`, `form_valid()`, сообщение об успехе |
| `/festivals/<slug>/edit/` | `FestivalUpdateView` | `UpdateView` | поиск по `slug`, `form_valid()`, сообщение |
| `/applications/` | `ApplicationListView` | `ListView` | фильтры, сортировка, пагинация, `get_queryset()` |
| `/applications/<id>/` | `ApplicationDetailView` | `DetailView` | `pk_url_kwarg`, `select_related()`, 404 для отсутствующей заявки |
| `/applications/create/` | `ApplicationCreateView` | `CreateView` | начальные значения из GET, `get_success_url()`, сообщение |
| `/applications/<id>/edit/` | `ApplicationUpdateView` | `UpdateView` | только активные заявки, сообщение |
| `/applications/statistics/` | `StatisticsView` | `TemplateView` | `aggregate()`, `annotate()`, группировка |
| `/participants/register/` | `ParticipantCreateView` | `CreateView` | после регистрации открывает форму заявки с участником |

Отмена заявки осталась функцией `application_cancel()` с `@require_POST`:
она не показывает страницу, а меняет статус и перенаправляет обратно.

### Контекст и переопределения

- `extra_context` и `get_context_data()` передают дополнительные данные:
  форму фильтра, статистику, результаты поиска, заявки фестиваля;
- `get_queryset()` выбирает и фильтрует объекты: поиск, статусы, даты,
  аннотации `taken`/`free`, `select_related()` для связанных моделей;
- `form_valid()` сохраняет объект через форму и добавляет сообщение
  `django.contrib.messages`, правила валидации остаются в формах ПР11;
- `get_initial()` подставляет дату фестиваля, а также фестиваль и
  участника из GET-параметров;
- `DetailView` сам возвращает 404, если объект не найден, поэтому
  отдельные ветки «не найдено» в шаблонах не нужны.

### Пагинация

`ApplicationListView` наследует `paginate_by = 3` от `DataMixin`.
`ListView` передаёт в шаблон `page_obj`, `paginator` и `is_paginated`,
а ссылки страниц сохраняют фильтры и сортировку через
`{% querystring page=... %}`. Метод `paginate_queryset()` переопределён:
нечисловой параметр `page` открывает первую страницу, а не отдаёт 404,
как было в прежней ручной пагинации.

## База данных SQLite (ПР7)

### Текущий этап разработки

На ПР7 данные проекта перенесены из JSON в базу данных SQLite:

- создана база данных `data/festivals.sqlite`;
- таблицы созданы командами из `sql/schema.sql`;
- данные перенесены из JSON скриптом `db/import_json.py`;
- SQL-запросы сохранены с комментариями в `sql/queries.sql` (17 запросов);
- на ПР7 Django-представления получали данные из SQLite через `sqlite3`
  (на ПР9 заменено на ORM).

JSON-хранилище ПР2–ПР6 (`storage.py`, `data/*.json`) сохранено: им
пользуется консольная версия, а JSON-файлы – исходные данные для импорта.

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

### Страницы проекта

- `/` – ближайшие фестивали;
- `/festivals/` – фестивали со свободными местами, поиск по названию,
  ссылка «Найти фестиваль со свободными местами»;
- `/festivals/available/` – форма: дата и нужное число мест, результат –
  фестивали, куда на эту дату ещё можно подать заявку;
- `/festivals/<id>/` – карточка фестиваля и заявки на него;
- `/applications/` – заявки: поиск, фильтры, сортировка, пагинация;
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
├── db/                – SQL-слой (ПР7) и перенос данных в ORM (ПР9)
│   ├── __init__.py
│   ├── database.py      – подключение, PRAGMA foreign_keys, выборки
│   ├── import_json.py   – перенос данных из JSON в SQLite (ПР7)
│   ├── inspect_source_db.py    – инспекция базы ПР7 (ПР9)
│   └── import_sqlite_to_orm.py – перенос базы ПР7 в модели ORM (ПР9)
├── sql/
│   ├── schema.sql       – создание таблиц
│   └── queries.sql      – SQL-запросы проекта
├── validators.py      – проверка email, телефона, даты рождения (из ПР1)
├── utils.py           – безопасный ввод и вспомогательные функции
├── festival_site/     – настройки Django-проекта
│   ├── settings.py
│   ├── urls.py          – корневые маршруты и handler404
│   ├── utils.py         – примесь DataMixin для классовых представлений (ПР13)
│   ├── asgi.py
│   └── wsgi.py
├── templates/         – шаблоны уровня проекта
│   ├── base.html        – базовый шаблон, сообщения
│   └── includes/
│       ├── navigation.html
│       └── form_fields.html – общий вывод полей формы (ПР11)
├── homepage/          – Django-приложение: главная, 404, статика
│   ├── static/homepage/
│   │   ├── css/style.css
│   │   ├── js/main.js
│   │   └── img/logo.png
│   ├── templates/homepage/
│   │   ├── index.html
│   │   └── 404.html
│   ├── urls.py
│   └── views.py         – HomePageView (TemplateView), 404 (ПР13)
├── festivals/         – Django-приложение: модель Festival и страницы
│   ├── models.py        – модель Festival, GeneratedField, slug, image
│   ├── forms.py         – FestivalForm, AvailableFestivalsForm (ПР11)
│   ├── admin.py         – админка фестиваля и inline заявок (ПР10)
│   ├── migrations/0001_initial.py
│   ├── migrations/0002_festival_is_large_festival_slug.py
│   ├── migrations/0003_populate_festival_slugs.py
│   ├── migrations/0004_alter_festival_slug.py
│   ├── migrations/0005_alter_festival_max_places.py
│   ├── migrations/0006_festival_image.py
│   ├── templates/festivals/
│   │   ├── festival_list.html
│   │   ├── festival_detail.html
│   │   ├── festival_form.html
│   │   ├── available.html
│   │   └── includes/festival_card.html
│   ├── urls.py
│   └── views.py         – ListView, DetailView, CreateView, UpdateView, FormView (ПР13)
├── participants/      – Django-приложение: модель Participant (ПР9)
│   ├── models.py
│   ├── forms.py         – ParticipantForm (ПР11)
│   ├── views.py         – ParticipantCreateView (ПР13)
│   ├── urls.py
│   ├── admin.py         – админка участника и inline заявок (ПР10)
│   ├── templates/participants/participant_form.html
│   └── migrations/0001_initial.py
├── applications/      – Django-приложение: модель Application и страницы
│   ├── models.py        – модель Application, ApplicationQuerySet (ПР9–ПР10)
│   ├── forms.py         – фильтр, ApplicationForm (ПР11)
│   ├── admin.py         – админка заявок и массовые действия (ПР10)
│   ├── migrations/0001_initial.py
│   ├── templates/applications/
│   │   ├── application_list.html
│   │   ├── application_detail.html
│   │   ├── application_form.html
│   │   ├── statistics.html
│   │   └── includes/application_status.html
│   ├── urls.py
│   └── views.py         – ListView, DetailView, CreateView, UpdateView, TemplateView (ПР13)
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
├── db.sqlite3         – база Django (создаётся migrate, в Git не хранится)
├── media/             – загруженные изображения (ПР11, в Git не хранится)
├── scripts/
│   └── pr10_orm_demo.py – демонстрация ORM-запросов ПР10 (SQL и результаты)
└── tests/
    ├── conftest.py      – фикстуры: тестовая база с данными проекта
    ├── test_festivals.py
    ├── test_participants.py
    ├── test_applications.py
    ├── test_storage.py
    ├── test_validators.py
    ├── test_database.py – схема, импорт, ключи, параметры
    ├── test_orm.py      – модели, связи, миграции, N+1, менеджер (ПР9–ПР10)
    ├── test_admin.py    – админка, inline, действия, GeneratedField (ПР10)
    ├── test_forms.py    – формы, валидация, CSRF, изображения (ПР11)
    ├── test_cbv.py      – классовые представления, DataMixin, пагинация (ПР13)
    └── test_web.py      – страницы Django с данными через ORM
```

## Запуск

Установка зависимостей:

```text
pip install -r requirements.txt
```

Веб-версия:

```text
python manage.py migrate
python db/import_sqlite_to_orm.py
python manage.py runserver
```

`migrate` создаёт таблицы в `db.sqlite3`, скрипт переносит в них данные из
`data/festivals.sqlite`. Если файла `data/festivals.sqlite` нет, сначала
выполнить `python -m db.import_json` (создаёт его из JSON).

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
ограничения CHECK, повторный импорт, параметры `?`). С ПР9 – тесты моделей и
связей (`PROTECT`, обратные связи, `cancel()`, CRUD), согласованности
миграций, скрипта переноса и страниц Django (фильтры, поиск, сортировка,
пагинация, некорректные параметры, 404) на тестовой базе pytest-django.
С ПР10 – тесты административной панели (регистрация моделей, столбцы,
поиск, фильтры, inline, массовые действия), `GeneratedField`, методов
менеджера и отсутствия N+1 при `select_related()`. С ПР11 – тесты форм
(фильтрация, возраст, телефон, свободные места, повторная заявка), CSRF,
создания и редактирования фестивалей и заявок, отмены POST-запросом и
загрузки изображений. С ПР13 – тесты классовых представлений: базовые
классы и `DataMixin`, заголовки страниц, пагинация и сохранение
GET-параметров, `get_context_data()`, `get_initial()`, ограничение
выборки `UpdateView` активными заявками.

Демонстрация ORM-запросов с SQL и результатами:

```text
python scripts/pr10_orm_demo.py
```

## Проверка качества кода

```text
flake8 . --extend-exclude=venv
```

## План развития

- аутентификация и разграничение прав участников и организаторов;
- формы обработки заявок организатором на сайте;
- разработка API;
- контейнеризация (Docker) и CI/CD.
