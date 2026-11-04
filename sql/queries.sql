-- ==========================================
-- Регистрация участников фестиваля: SQL-запросы (ПР7)
-- ==========================================
-- Проверка: sqlite3 data/festivals.sqlite
-- Конкретные значения (даты, статус, порог) указаны для проверки
-- в SQLite CLI, в Django-представлениях они передаются параметрами ?.
-- Активные заявки (занимают место) – статусы 'Отправлена' и 'Одобрена'.


-- ------------------------------------------
-- 1. ВЫБОРКА СПИСКОВ
-- ------------------------------------------

-- Запрос 1. Список фестивалей по дате проведения
-- (основа страницы /festivals/)
SELECT
    id,
    name,
    festival_date,
    max_places
FROM festivals
ORDER BY festival_date;

-- Запрос 2. Список участников по имени
SELECT
    id,
    name,
    email,
    phone,
    birth_date
FROM participants
ORDER BY name;

-- Запрос 3. Три ближайших фестиваля – ORDER BY + LIMIT/OFFSET
-- (блок «Ближайшие фестивали» на главной странице /)
SELECT
    id,
    name,
    festival_date
FROM festivals
WHERE festival_date >= '2026-11-05'
ORDER BY festival_date
LIMIT 3 OFFSET 0;


-- ------------------------------------------
-- 2. ФИЛЬТРАЦИЯ (WHERE)
-- ------------------------------------------

-- Запрос 4. Поиск фестиваля по части названия
-- (форма поиска на /festivals/?q=...)
SELECT
    id,
    name,
    festival_date,
    max_places
FROM festivals
WHERE name LIKE '%' || 'джаз' || '%'
ORDER BY festival_date;

-- Запрос 5. Заявки с заданным статусом
-- (фильтр на /applications/?status=...)
SELECT
    id,
    festival_id,
    participant_id,
    status
FROM applications
WHERE status = 'Отправлена'
ORDER BY id;

-- Запрос 6. Участники без указанного телефона (проверка NULL)
SELECT
    id,
    name,
    email
FROM participants
WHERE phone IS NULL
ORDER BY name;

-- Запрос 7. Фестивали в заданном интервале дат – BETWEEN
SELECT
    name,
    festival_date
FROM festivals
WHERE festival_date BETWEEN '2026-12-01' AND '2027-03-31'
ORDER BY festival_date;


-- ------------------------------------------
-- 3. СОЕДИНЕНИЕ ТАБЛИЦ (JOIN)
-- ------------------------------------------

-- Запрос 8. Полная информация о заявках: фестиваль и участник
-- (страница /applications/)
SELECT
    applications.id,
    applications.status,
    festivals.id AS festival_id,
    festivals.name AS festival_name,
    festivals.festival_date,
    participants.name AS participant_name,
    participants.email
FROM applications
JOIN festivals
    ON applications.festival_id = festivals.id
JOIN participants
    ON applications.participant_id = participants.id
ORDER BY applications.id;

-- Запрос 9. Карточка одной заявки
-- (страница /applications/<id>/)
SELECT
    applications.id,
    applications.status,
    festivals.id AS festival_id,
    festivals.name AS festival_name,
    festivals.festival_date,
    participants.name AS participant_name,
    participants.email,
    participants.phone
FROM applications
JOIN festivals
    ON applications.festival_id = festivals.id
JOIN participants
    ON applications.participant_id = participants.id
WHERE applications.id = 1;

-- Запрос 10. Участники, подавшие заявки на выбранный фестиваль
-- (список заявок на странице /festivals/<id>/)
SELECT
    applications.id,
    applications.status,
    participants.name AS participant_name
FROM applications
JOIN participants
    ON applications.participant_id = participants.id
WHERE applications.festival_id = 1
ORDER BY participants.name;


-- ------------------------------------------
-- 4. АГРЕГАТНЫЕ ФУНКЦИИ
-- ------------------------------------------

-- Запрос 11. Количество активных заявок
-- (страница статистики /applications/statistics/)
SELECT
    COUNT(*) AS active_count
FROM applications
WHERE status IN ('Отправлена', 'Одобрена');

-- Запрос 12. Сводка по фестивалям: COUNT, SUM, AVG, MIN, MAX
-- (страница статистики)
SELECT
    COUNT(*) AS festivals_count,
    SUM(max_places) AS total_places,
    ROUND(AVG(max_places), 1) AS avg_places,
    MIN(festival_date) AS first_date,
    MAX(festival_date) AS last_date
FROM festivals;


-- ------------------------------------------
-- 5. ГРУППИРОВКА (GROUP BY) И ФИЛЬТРАЦИЯ ГРУПП (HAVING)
-- ------------------------------------------

-- Запрос 13. Количество заявок по статусам
-- (страницы /applications/ и статистики)
SELECT
    status,
    COUNT(*) AS applications_count
FROM applications
GROUP BY status
ORDER BY status;

-- Запрос 14. Занятые и свободные места каждого фестиваля
-- LEFT JOIN сохраняет фестивали без заявок (занято 0)
-- (страница /festivals/ и статистика)
SELECT
    festivals.id,
    festivals.name,
    festivals.festival_date,
    festivals.max_places,
    COUNT(applications.id) AS taken,
    festivals.max_places - COUNT(applications.id) AS free
FROM festivals
LEFT JOIN applications
    ON applications.festival_id = festivals.id
    AND applications.status IN ('Отправлена', 'Одобрена')
GROUP BY festivals.id, festivals.name, festivals.festival_date,
    festivals.max_places
ORDER BY festivals.festival_date;

-- Запрос 15. Фестивали, на которые можно подать заявку на дату
-- и где свободно не меньше заданного числа мест – GROUP BY + HAVING
-- (страница поиска /festivals/available/?date=...&places=...)
SELECT
    festivals.id,
    festivals.name,
    festivals.festival_date,
    festivals.max_places,
    festivals.max_places - COUNT(applications.id) AS free
FROM festivals
LEFT JOIN applications
    ON applications.festival_id = festivals.id
    AND applications.status IN ('Отправлена', 'Одобрена')
WHERE festivals.festival_date >= '2026-11-05'
GROUP BY festivals.id, festivals.name, festivals.festival_date,
    festivals.max_places
HAVING festivals.max_places - COUNT(applications.id) >= 1
ORDER BY festivals.festival_date;

-- Запрос 16. Популярные фестивали: активных заявок не меньше порога
-- (страница статистики)
SELECT
    festivals.name,
    COUNT(applications.id) AS active_count
FROM festivals
JOIN applications
    ON applications.festival_id = festivals.id
WHERE applications.status IN ('Отправлена', 'Одобрена')
GROUP BY festivals.id, festivals.name
HAVING COUNT(applications.id) >= 2
ORDER BY active_count DESC, festivals.name;

-- Запрос 17. Активность участников: всего заявок и активных
-- (страница статистики)
SELECT
    participants.name,
    COUNT(applications.id) AS total_count,
    SUM(CASE WHEN applications.status IN ('Отправлена', 'Одобрена')
        THEN 1 ELSE 0 END) AS active_count
FROM participants
LEFT JOIN applications
    ON applications.participant_id = participants.id
GROUP BY participants.id, participants.name
ORDER BY total_count DESC, participants.name;
