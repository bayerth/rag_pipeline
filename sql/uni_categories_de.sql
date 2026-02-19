-- DML
INSERT INTO lv_category (category_key)
VALUES ('lehrformen'),
       ('pruefungsleistungen'),
       ('weitere_abkuerzungen');

-- Lehrformen
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'V', 'Vorlesung'
FROM lv_category
WHERE category_key = 'lehrformen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'Ü', 'Übung'
FROM lv_category
WHERE category_key = 'lehrformen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'V+Ü', 'Vorlesung mit integrierter Übung'
FROM lv_category
WHERE category_key = 'lehrformen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'P', 'Praktikum'
FROM lv_category
WHERE category_key = 'lehrformen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'S', 'Seminar'
FROM lv_category
WHERE category_key = 'lehrformen';

-- Prüfungsleistungen (K(xx) and T(xx) excluded)
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'K60', 'Klausur mit Dauer 60 Minuten'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'K90', 'Klausur mit Dauer 90 Minuten'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'K120', 'Klausur mit Dauer 120 Minuten'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'T60', 'Testat mit Dauer 60 Minuten'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'T90', 'Testat mit Dauer 90 Minuten'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'T120', 'Testat mit Dauer 120 Minuten'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'PA', 'Praktische Arbeit'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'D', 'Dokumentation'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'PF', 'Portfolio'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'B', 'Bachelorprüfung'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'BA', 'Bachelorarbeit'
FROM lv_category
WHERE category_key = 'pruefungsleistungen';

-- Weitere Abkürzungen
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'ECTS', 'Anzahl der zu erreichenden Leistungspunkte (§ 3)'
FROM lv_category
WHERE category_key = 'weitere_abkuerzungen';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'SWS', 'Anzahl der Semesterwochenstunden'
FROM lv_category
WHERE category_key = 'weitere_abkuerzungen';