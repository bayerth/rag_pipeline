CREATE SCHEMA uni if NOT EXISTS;
use uni;

CREATE TABLE department
(
    id   INT         NOT NULL
        PRIMARY KEY,
    name VARCHAR(45) NOT NULL
);

-- ... existing code ...

CREATE TABLE degree_program
(
    id   INT NOT NULL
        PRIMARY KEY,
    name VARCHAR(45) NULL
);

CREATE TABLE semester
(
    id                 INT PRIMARY KEY,
    code               VARCHAR(10) NOT NULL, -- e.g. 'WS2025'
    typ                ENUM('WS','SS') NOT NULL,
    start_date         DATE        NOT NULL,
    end_date           DATE        NOT NULL,
    lecture_start_date DATE        NOT NULL,
    lecture_end_date   DATE        NOT NULL,
    UNIQUE (code)
);

CREATE TABLE study_examination_regulation
(
    id                INT NOT NULL
        PRIMARY KEY,
    semester_id       INT NOT NULL,
    degree_program_id INT NOT NULL,
    CONSTRAINT fk_ser_degree_program
        FOREIGN KEY (degree_program_id) REFERENCES degree_program (id),
    CONSTRAINT fk_ser_semester
        FOREIGN KEY (semester_id) REFERENCES semester (id)
);

CREATE INDEX fk_ser_degree_program_idx
    ON study_examination_regulation (degree_program_id);

CREATE INDEX fk_ser_semester_idx
    ON study_examination_regulation (semester_id);

-- ... existing code ...

CREATE TABLE enrollment
(
    degree_program_id    INT NOT NULL,
    matriculation_number INT NOT NULL,
    semester_id          INT NOT NULL,
    PRIMARY KEY (degree_program_id, matriculation_number),
    CONSTRAINT fk_degree_program_has_student_program
        FOREIGN KEY (degree_program_id) REFERENCES degree_program (id),
    CONSTRAINT fk_degree_program_has_student_student
        FOREIGN KEY (matriculation_number) REFERENCES student (matriculation_number),
    CONSTRAINT fk_enrollment_semester
        FOREIGN KEY (semester_id) REFERENCES semester (id)
);

CREATE INDEX fk_degree_program_has_student_program_idx
    ON enrollment (degree_program_id);

CREATE INDEX fk_degree_program_has_student_student_idx
    ON enrollment (matriculation_number);

CREATE INDEX fk_enrollment_semester_idx
    ON enrollment (semester_id);

-- ... existing code ...

CREATE TABLE lv_category
(
    category_id  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_key VARCHAR(64) NOT NULL UNIQUE
);

CREATE TABLE lv_item
(
    item_id     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    category_id INTEGER      NOT NULL,
    code        VARCHAR(16)  NOT NULL,
    description VARCHAR(255) NOT NULL,
    CONSTRAINT fk_lv_item_category
        FOREIGN KEY (category_id) REFERENCES lv_category (category_id),
    CONSTRAINT uq_lv_item_category_code
        UNIQUE (category_id, code)
);

CREATE TABLE course_registration
(
    matriculation_number INT NOT NULL,
    course_id            INT NOT NULL,
    semester_id          INT NOT NULL,
    PRIMARY KEY (matriculation_number, course_id, semester_id),
    CONSTRAINT fk_student_has_course_student
        FOREIGN KEY (matriculation_number) REFERENCES student (matriculation_number),
    CONSTRAINT fk_student_has_course_course
        FOREIGN KEY (course_id) REFERENCES course (id),
    CONSTRAINT fk_course_registration_semester
        FOREIGN KEY (semester_id) REFERENCES semester (id)
);

CREATE INDEX fk_student_has_course_student_idx
    ON course_registration (matriculation_number);

CREATE INDEX fk_student_has_course_course_idx
    ON course_registration (course_id);

CREATE INDEX fk_course_registration_semester_idx
    ON course_registration (semester_id);

CREATE TABLE exam
(
    course_id   INT  NOT NULL,
    semester_id INT  NOT NULL,
    exam_date   DATE NOT NULL,
    room        CHAR(6) NULL,
    PRIMARY KEY (course_id, semester_id),
    CONSTRAINT fk_exam_course
        FOREIGN KEY (course_id) REFERENCES course (id),
    CONSTRAINT fk_exam_semester
        FOREIGN KEY (semester_id) REFERENCES semester (id)
);

CREATE INDEX fk_exam_semester_idx
    ON exam (semester_id);

CREATE TABLE teaching_assignment
(
    personnel_number INT NOT NULL,
    course_id        INT NOT NULL,
    semester_id      INT NOT NULL,
    PRIMARY KEY (personnel_number, course_id, semester_id),
    CONSTRAINT fk_teaching_assignment_course
        FOREIGN KEY (course_id) REFERENCES course (id),
    CONSTRAINT fk_teaching_assignment_lecturer
        FOREIGN KEY (personnel_number) REFERENCES lecturer (personnel_number),
    CONSTRAINT fk_teaching_assignment_semester
        FOREIGN KEY (semester_id) REFERENCES semester (id)
);

CREATE INDEX lecturer_idx
    ON teaching_assignment (personnel_number);

CREATE INDEX course_idx
    ON teaching_assignment (course_id);

CREATE INDEX fk_teaching_assignment_semester_idx
    ON teaching_assignment (semester_id);

CREATE TABLE exam_registration
(
    matriculation_number INT NOT NULL,
    course_id            INT NOT NULL,
    semester_id          INT NOT NULL,
    cancelled            CHAR NULL,
    PRIMARY KEY (matriculation_number, course_id, semester_id),
    CONSTRAINT fk_student_has_exam_exam
        FOREIGN KEY (course_id, semester_id) REFERENCES exam (course_id, semester_id),
    CONSTRAINT fk_student_has_exam_student
        FOREIGN KEY (matriculation_number) REFERENCES student (matriculation_number),
    CONSTRAINT fk_exam_registration_semester
        FOREIGN KEY (semester_id) REFERENCES semester (id)
);

CREATE TABLE result
(
    matriculation_number INT NOT NULL,
    course_id            INT NOT NULL,
    semester_id          INT NOT NULL,
    grade                INT NOT NULL,
    attempt              INT NOT NULL,
    PRIMARY KEY (matriculation_number, course_id, semester_id),
    CONSTRAINT fk_result_exam_registration
        FOREIGN KEY (matriculation_number, course_id, semester_id)
            REFERENCES exam_registration (matriculation_number, course_id, semester_id)
);

CREATE INDEX fk_student_has_exam_exam_idx
    ON exam_registration (course_id, semester_id);

CREATE INDEX fk_student_has_exam_student_idx
    ON exam_registration (matriculation_number);

CREATE INDEX fk_exam_registration_semester_idx
    ON exam_registration (semester_id);

-- ... existing code ...