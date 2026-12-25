-- IRON HOUSE. Учебные данные для новой базы
BEGIN;
SET LOCAL search_path TO public;

INSERT INTO halls (id, name, capacity, is_group) VALUES
    (1, 'Групповой зал', 30, TRUE),
    (2, 'Тренажёрный зал', NULL, FALSE);

INSERT INTO group_types (id, name, duration_minutes, description) VALUES
    (1, 'Пилатес', 60, NULL),
    (2, 'Растяжка', 60, NULL),
    (3, 'Танцы', 60, NULL),
    (4, 'Функциональный тренинг', 60, NULL),
    (6, 'TRX', 60, NULL),
    (7, 'Йога', 60, NULL),
    (8, 'Зумба', 60, NULL),
    (9, 'Латина', 60, NULL),
    (10, 'Кардио', 60, NULL);

INSERT INTO membership_types (id, name, kind, duration_days, visits_total, price, is_active) VALUES
    (1, 'Безлимит 1 месяц', 'unlimited', 30, NULL, 3000.00, TRUE),
    (2, 'Безлимит 3 месяца', 'unlimited', 90, NULL, 8000.00, TRUE),
    (3, 'Безлимит 6 месяцев', 'unlimited', 180, NULL, 14000.00, TRUE),
    (4, 'Безлимит 12 месяцев', 'unlimited', 365, NULL, 24000.00, TRUE),
    (5, 'Разовое посещение', 'visits', NULL, 1, 500.00, TRUE),
    (6, '12 посещений', 'visits', NULL, 12, 5000.00, TRUE),
    (7, 'Секция ТА', 'unlimited', 365, NULL, 0.00, TRUE);

INSERT INTO rank_standards (id, gender, weight_class, rank_code, total_kg, sort_order) VALUES
    (217, 'male', '55', 'МСМК', 260, 0),
    (218, 'male', '55', 'МС', 200, 0),
    (219, 'male', '55', 'КМС', 155, 0),
    (220, 'male', '55', 'I', 135, 0),
    (221, 'male', '55', 'II', 120, 0),
    (222, 'male', '55', 'III', 105, 0),
    (223, 'male', '60', 'МСМК', 275, 1),
    (224, 'male', '60', 'МС', 230, 1),
    (225, 'male', '60', 'КМС', 180, 1),
    (226, 'male', '60', 'I', 165, 1),
    (227, 'male', '60', 'II', 145, 1),
    (228, 'male', '60', 'III', 125, 1),
    (229, 'male', '65', 'МСМК', 300, 2),
    (230, 'male', '65', 'МС', 250, 2),
    (231, 'male', '65', 'КМС', 195, 2),
    (232, 'male', '65', 'I', 175, 2),
    (233, 'male', '65', 'II', 155, 2),
    (234, 'male', '65', 'III', 135, 2),
    (235, 'male', '70', 'МСМК', 315, 3),
    (236, 'male', '70', 'МС', 265, 3),
    (237, 'male', '70', 'КМС', 210, 3),
    (238, 'male', '70', 'I', 190, 3),
    (239, 'male', '70', 'II', 165, 3),
    (240, 'male', '70', 'III', 140, 3),
    (241, 'male', '75', 'МСМК', 335, 4),
    (242, 'male', '75', 'МС', 285, 4),
    (243, 'male', '75', 'КМС', 225, 4),
    (244, 'male', '75', 'I', 200, 4),
    (245, 'male', '75', 'II', 175, 4),
    (246, 'male', '75', 'III', 155, 4),
    (247, 'male', '85', 'МСМК', 355, 5),
    (248, 'male', '85', 'МС', 305, 5),
    (249, 'male', '85', 'КМС', 235, 5),
    (250, 'male', '85', 'I', 215, 5),
    (251, 'male', '85', 'II', 190, 5),
    (252, 'male', '85', 'III', 165, 5),
    (253, 'male', '95', 'МСМК', 370, 6),
    (254, 'male', '95', 'МС', 315, 6),
    (255, 'male', '95', 'КМС', 250, 6),
    (256, 'male', '95', 'I', 230, 6),
    (257, 'male', '95', 'II', 200, 6),
    (258, 'male', '95', 'III', 175, 6),
    (259, 'male', '110', 'МСМК', 400, 7),
    (260, 'male', '110', 'МС', 340, 7),
    (261, 'male', '110', 'КМС', 275, 7),
    (262, 'male', '110', 'I', 245, 7),
    (263, 'male', '110', 'II', 225, 7),
    (264, 'male', '110', 'III', 200, 7),
    (265, 'male', '110+', 'МСМК', 410, 8),
    (266, 'male', '110+', 'МС', 350, 8),
    (267, 'male', '110+', 'КМС', 280, 8),
    (268, 'male', '110+', 'I', 255, 8),
    (269, 'male', '110+', 'II', 230, 8),
    (270, 'male', '110+', 'III', 205, 8),
    (271, 'female', '45', 'МСМК', 155, 0),
    (272, 'female', '45', 'МС', 120, 0),
    (273, 'female', '45', 'КМС', 100, 0),
    (274, 'female', '45', 'I', 90, 0),
    (275, 'female', '45', 'II', 80, 0),
    (276, 'female', '45', 'III', 70, 0),
    (277, 'female', '49', 'МСМК', 170, 1),
    (278, 'female', '49', 'МС', 130, 1),
    (279, 'female', '49', 'КМС', 105, 1),
    (280, 'female', '49', 'I', 100, 1),
    (281, 'female', '49', 'II', 87, 1),
    (282, 'female', '49', 'III', 77, 1),
    (283, 'female', '53', 'МСМК', 185, 2),
    (284, 'female', '53', 'МС', 145, 2),
    (285, 'female', '53', 'КМС', 115, 2),
    (286, 'female', '53', 'I', 105, 2),
    (287, 'female', '53', 'II', 95, 2),
    (288, 'female', '53', 'III', 85, 2),
    (289, 'female', '57', 'МСМК', 195, 3),
    (290, 'female', '57', 'МС', 155, 3),
    (291, 'female', '57', 'КМС', 120, 3),
    (292, 'female', '57', 'I', 110, 3),
    (293, 'female', '57', 'II', 100, 3),
    (294, 'female', '57', 'III', 90, 3),
    (295, 'female', '61', 'МСМК', 210, 4),
    (296, 'female', '61', 'МС', 160, 4),
    (297, 'female', '61', 'КМС', 130, 4),
    (298, 'female', '61', 'I', 120, 4),
    (299, 'female', '61', 'II', 110, 4),
    (300, 'female', '61', 'III', 95, 4),
    (301, 'female', '69', 'МСМК', 225, 5),
    (302, 'female', '69', 'МС', 170, 5),
    (303, 'female', '69', 'КМС', 140, 5),
    (304, 'female', '69', 'I', 130, 5),
    (305, 'female', '69', 'II', 115, 5),
    (306, 'female', '69', 'III', 105, 5),
    (307, 'female', '77', 'МСМК', 230, 6),
    (308, 'female', '77', 'МС', 185, 6),
    (309, 'female', '77', 'КМС', 150, 6),
    (310, 'female', '77', 'I', 140, 6),
    (311, 'female', '77', 'II', 125, 6),
    (312, 'female', '77', 'III', 115, 6),
    (313, 'female', '86', 'МСМК', 240, 7),
    (314, 'female', '86', 'МС', 195, 7),
    (315, 'female', '86', 'КМС', 165, 7),
    (316, 'female', '86', 'I', 150, 7),
    (317, 'female', '86', 'II', 135, 7),
    (318, 'female', '86', 'III', 125, 7),
    (319, 'female', '86+', 'МСМК', 250, 8),
    (320, 'female', '86+', 'МС', 200, 8),
    (321, 'female', '86+', 'КМС', 175, 8),
    (322, 'female', '86+', 'I', 160, 8),
    (323, 'female', '86+', 'II', 140, 8),
    (324, 'female', '86+', 'III', 130, 8);

-- Учебные учётные записи
INSERT INTO users (id, login, password_hash, role, last_name, first_name, is_active, created_at) VALUES
    (1, 'admin', '$2b$12$f13d8ch33WPsVr8Xc3WZAe1Rgw0Luk5ivxoZZ13bii5YJrJ6mESry', 'admin', 'Смирнов', 'Андрей', TRUE, CURRENT_DATE - 30),
    (2, 'kornev', '$2b$12$y/krVxfPrSKCNwVlFWSlfOm/E5VOJX2LMqfNIuKrDiur4rtlmQJvO', 'trainer', 'Корнев', 'Тимофей', TRUE, CURRENT_DATE - 30),
    (3, 'orlova', '$2b$12$oSrn0IObdx8xdjxKoK4oJuoB4jjNeVi8dL3sKfx9P4RATPZgt2pXC', 'trainer', 'Орлова', 'Мария', TRUE, CURRENT_DATE - 30),
    (4, 'belov', '$2b$12$A.2hOd3xh9Km2MVwEPBQS.ZhQeR.dE27ePJSrI6mfqYxjLWdwJ68S', 'trainer', 'Белов', 'Антон', TRUE, CURRENT_DATE - 30),
    (5, 'ivanov', '$2b$12$ZDtpNpScthO1KKDfTQfp1eK/tibtu02hf8swz.Z8xU8iR9wfIyO4m', 'client', 'Иванов', 'Алексей', TRUE, CURRENT_DATE - 30),
    (6, 'petrova', '$2b$12$gzeCIh6JGoPMg.fr9ytCXO/0wMLj3cORRzAYu3pqwZXl1NxFLe0Sy', 'client', 'Петрова', 'Анна', TRUE, CURRENT_DATE - 30),
    (7, 'sokolov', '$2b$12$QZmWOGHiWjn2zc/57nSwA.0j5yJNnmTU3g.ZkihNurFClOkx2xcjm', 'client', 'Соколов', 'Дмитрий', TRUE, CURRENT_DATE - 30),
    (8, 'coach', '$2b$12$j9EEiMv9b0tmOBYHNP/An.j4v8Zd8fcKqjqSWpOkIVXxVnqeMzWnK', 'trainer', 'Волков', 'Сергей', TRUE, CURRENT_DATE - 30);

INSERT INTO trainer_profiles
    (id, user_id, specialization, experience_years, is_head, payment_type, personal_price, salary, club_share)
VALUES
    (1, 2, 'Групповые занятия', 8, FALSE, 'per_session', 1200, NULL, 40),
    (2, 3, 'Йога и растяжка', 6, FALSE, 'per_session', 1000, NULL, 40),
    (3, 4, 'Пилатес и функциональный тренинг', 4, FALSE, 'per_session', 1000, NULL, 40),
    (4, 8, 'Тяжёлая атлетика', 15, TRUE, 'salary', NULL, 90000, 40);

INSERT INTO schedule_template_items (id, weekday, start_time, group_type_id, trainer_id, hall_id, capacity) VALUES
    (1, 0, '08:00:00', 7, 2, 1, 30),
    (2, 1, '08:00:00', 7, 2, 1, 30),
    (3, 2, '08:00:00', 7, 2, 1, 30),
    (4, 3, '08:00:00', 7, 2, 1, 30),
    (5, 4, '08:00:00', 7, 2, 1, 30),
    (6, 5, '08:00:00', 7, 2, 1, 30),
    (7, 2, '09:00:00', 1, 3, 1, 30),
    (8, 5, '09:00:00', 1, 3, 1, 30),
    (9, 4, '09:00:00', 1, 3, 1, 30),
    (10, 6, '09:00:00', 1, 3, 1, 30),
    (11, 1, '09:00:00', 1, 3, 1, 30),
    (12, 0, '18:00:00', 4, 3, 1, 30),
    (13, 1, '18:00:00', 4, 3, 1, 30),
    (14, 2, '18:00:00', 4, 3, 1, 30),
    (15, 3, '18:00:00', 4, 3, 1, 30),
    (16, 4, '18:00:00', 4, 3, 1, 30),
    (17, 5, '18:00:00', 4, 3, 1, 30),
    (18, 6, '18:00:00', 4, 3, 1, 30),
    (19, 0, '19:00:00', 8, 1, 1, 30),
    (20, 2, '19:00:00', 8, 1, 1, 30),
    (21, 4, '19:00:00', 8, 1, 1, 30),
    (22, 1, '19:00:00', 3, 1, 1, 30),
    (23, 3, '19:00:00', 3, 1, 1, 30),
    (24, 5, '19:00:00', 3, 1, 1, 30),
    (25, 6, '19:00:00', 9, 1, 1, 30),
    (26, 2, '20:00:00', 9, 1, 1, 30),
    (27, 4, '20:00:00', 9, 1, 1, 30),
    (28, 0, '12:00:00', 2, 2, 1, 30),
    (29, 3, '12:00:00', 2, 2, 1, 30),
    (30, 6, '12:00:00', 2, 2, 1, 30);

-- Занятия за прошлую неделю и на ближайшие две недели
INSERT INTO group_sessions
    (group_type_id, trainer_id, hall_id, start_time, end_time, capacity, status, kind)
SELECT t.group_type_id, t.trainer_id, t.hall_id,
       day + t.start_time, day + t.start_time + make_interval(mins => g.duration_minutes),
       t.capacity, CASE WHEN day + t.start_time < LOCALTIMESTAMP THEN 'done' ELSE 'planned' END,
       'regular'
FROM (SELECT CURRENT_DATE + n AS day FROM generate_series(-7, 14) AS n) AS days
JOIN schedule_template_items t ON t.weekday = EXTRACT(ISODOW FROM day) - 1
JOIN group_types g ON g.id = t.group_type_id
ORDER BY day, t.start_time;

INSERT INTO client_memberships
    (id, client_id, membership_type_id, start_date, end_date, visits_left, status, created_at)
VALUES
    (1, 5, 6, CURRENT_DATE - 10, NULL, 11, 'active', CURRENT_DATE - 10),
    (2, 6, 1, CURRENT_DATE - 5, CURRENT_DATE + 24, NULL, 'active', CURRENT_DATE - 5);

INSERT INTO group_enrollments (group_session_id, client_id, enrolled_at, status)
SELECT id, 5, start_time - INTERVAL '1 day', 'attended'
FROM group_sessions
WHERE start_time::date = CURRENT_DATE - 2
ORDER BY start_time LIMIT 1;

INSERT INTO group_enrollments (group_session_id, client_id, status)
SELECT id, 6, 'enrolled'
FROM group_sessions
WHERE start_time::date = CURRENT_DATE + 1 AND trainer_id = 1
ORDER BY start_time LIMIT 1;

INSERT INTO visits (client_membership_id, visit_datetime, registered_by)
SELECT 1, g.start_time - INTERVAL '10 minutes', 1
FROM group_enrollments e JOIN group_sessions g ON g.id = e.group_session_id
WHERE e.client_id = 5;

INSERT INTO trainer_slots (id, trainer_id, start_time, end_time, is_booked, capacity) VALUES
    (1, 2, CURRENT_DATE - 1 + TIME '14:00', CURRENT_DATE - 1 + TIME '16:00', TRUE, 1),
    (2, 1, CURRENT_DATE + 1 + TIME '10:00', CURRENT_DATE + 1 + TIME '12:00', FALSE, 2),
    (3, 3, CURRENT_DATE + 2 + TIME '14:00', CURRENT_DATE + 2 + TIME '16:00', FALSE, 2);

INSERT INTO personal_trainings (id, slot_id, client_id, trainer_id, price, status, created_at, club_share)
VALUES (1, 1, 6, 2, 1000, 'done', CURRENT_DATE - 3, 40);

INSERT INTO visits (client_membership_id, visit_datetime, registered_by)
VALUES (2, CURRENT_DATE - 1 + TIME '13:50', 1);

INSERT INTO payments
    (client_id, amount, method, payment_date, client_membership_id, personal_training_id, accepted_by)
VALUES
    (5, 5000, 'card', CURRENT_DATE - 10, 1, NULL, 1),
    (6, 3000, 'cash', CURRENT_DATE - 5, 2, NULL, 1),
    (6, 1000, 'card', CURRENT_DATE - 1 + TIME '14:00', NULL, 1, 1);

-- Секция тяжёлой атлетики
INSERT INTO section_members (id, client_id, joined_at, added_by, gender)
VALUES (1, 5, CURRENT_DATE - 10, 8, 'male');

INSERT INTO section_attendance (member_id, session_date, session_part, marked_by, marked_at)
VALUES (1, CURRENT_DATE - 2, 'evening', 8, CURRENT_DATE - 2 + TIME '19:00');

INSERT INTO section_records
    (member_id, record_date, weight_class, snatch, clean_and_jerk, rank_code, created_by)
VALUES
    (1, CURRENT_DATE - 2, '55', 80, 100, calculate_rank('male', '55', 180), 8);

INSERT INTO audit_log (user_id, action, table_name, record_id, details)
VALUES (8, 'create', 'section_records', 1, 'Внесён результат аттестации');

-- Продолжаем нумерацию после явно заданных идентификаторов
SELECT setval(pg_get_serial_sequence('users', 'id'), MAX(id)) FROM users;
SELECT setval(pg_get_serial_sequence('trainer_profiles', 'id'), MAX(id)) FROM trainer_profiles;
SELECT setval(pg_get_serial_sequence('halls', 'id'), MAX(id)) FROM halls;
SELECT setval(pg_get_serial_sequence('group_types', 'id'), MAX(id)) FROM group_types;
SELECT setval(pg_get_serial_sequence('membership_types', 'id'), MAX(id)) FROM membership_types;
SELECT setval(pg_get_serial_sequence('rank_standards', 'id'), MAX(id)) FROM rank_standards;
SELECT setval(pg_get_serial_sequence('schedule_template_items', 'id'), MAX(id)) FROM schedule_template_items;
SELECT setval(pg_get_serial_sequence('client_memberships', 'id'), MAX(id)) FROM client_memberships;
SELECT setval(pg_get_serial_sequence('trainer_slots', 'id'), MAX(id)) FROM trainer_slots;
SELECT setval(pg_get_serial_sequence('personal_trainings', 'id'), MAX(id)) FROM personal_trainings;
SELECT setval(pg_get_serial_sequence('section_members', 'id'), MAX(id)) FROM section_members;

COMMIT;
