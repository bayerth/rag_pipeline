-- DDL
CREATE TABLE lv_category if NOT EXISTS
    (
        category_id
        INTEGER
        GENERATED
        ALWAYS AS
        IDENTITY
        PRIMARY
        KEY,
        category_key
        VARCHAR
    (
        64
    ) NOT NULL UNIQUE
    );

CREATE TABLE lv_item if NOT EXISTS
    (
        item_id
        INTEGER
        GENERATED
        ALWAYS AS
        IDENTITY
        PRIMARY
        KEY,
        category_id
        INTEGER
        NOT
        NULL,
        code
        VARCHAR
    (
        16
    ) NOT NULL,
    description VARCHAR
    (
        255
    ) NOT NULL,
    CONSTRAINT fk_lv_item_category
    FOREIGN KEY
    (
        category_id
    ) REFERENCES lv_category
    (
        category_id
    ),
    CONSTRAINT uq_lv_item_category_code
    UNIQUE
    (
        category_id,
        code
    )
    );

-- DML
INSERT INTO lv_category (category_key)
VALUES ('teaching_forms'),
       ('exams'),
       ('other_abbreviations');

-- Teaching Forms
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'L', 'Lecture'
FROM lv_category
WHERE category_key = 'teaching_forms';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'E', 'Exercise'
FROM lv_category
WHERE category_key = 'teaching_forms';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'L+E', 'Lecture with integrated exercise'
FROM lv_category
WHERE category_key = 'teaching_forms';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'P', 'Practical'
FROM lv_category
WHERE category_key = 'teaching_forms';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'S', 'Seminar'
FROM lv_category
WHERE category_key = 'teaching_forms';

-- Exams
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'E60', 'Exam with duration of 60 minutes'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'E90', 'Exam with duration of 90 minutes'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'E120', 'Exam with duration of 120 minutes'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'C60', 'Certificate with duration of 60 minutes'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'C90', 'Certificate with duration of 90 minutes'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'C120', 'Certificate with duration of 120 minutes'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'PW', 'Practical Work'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'D', 'Documentation'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'PF', 'Portfolio'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'BE', 'Bachelor Exam'
FROM lv_category
WHERE category_key = 'exams';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'BT', 'Bachelor Thesis'
FROM lv_category
WHERE category_key = 'exams';

-- Other Abbreviations
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'ECTS', 'Number of credit points to be achieved (§ 3)'
FROM lv_category
WHERE category_key = 'other_abbreviations';
INSERT INTO lv_item (category_id, code, description)
SELECT category_id, 'CH', 'Number of contact hours per week'
FROM lv_category
WHERE category_key = 'other_abbreviations';
