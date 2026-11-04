-- ==========================================
-- Регистрация участников фестиваля:
-- структура базы данных (ПР7)
-- ==========================================
-- Даты хранятся строками в формате YYYY-MM-DD:
-- такие строки корректно сравниваются и сортируются средствами SQL.

-- Фестивали
CREATE TABLE IF NOT EXISTS festivals (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    festival_date TEXT NOT NULL,
    max_places INTEGER NOT NULL CHECK (max_places > 0)
);

-- Участники (телефон необязателен – допускается NULL)
CREATE TABLE IF NOT EXISTS participants (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT,
    birth_date TEXT NOT NULL
);

-- Заявки: связь участника с фестивалем
CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY,
    festival_id INTEGER NOT NULL,
    participant_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'Отправлена'
        CHECK (status IN ('Отправлена', 'Одобрена', 'Отклонена', 'Отменена')),
    FOREIGN KEY (festival_id) REFERENCES festivals(id),
    FOREIGN KEY (participant_id) REFERENCES participants(id)
);
