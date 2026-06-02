CREATE TABLE exams (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    class_id INTEGER REFERENCES classes(id),
    exam_date DATE
);

CREATE TABLE marks (
    id SERIAL PRIMARY KEY,
    exam_id INTEGER REFERENCES exams(id),
    student_id INTEGER REFERENCES students(id),
    subject_id INTEGER REFERENCES subjects(id),
    score NUMERIC
);