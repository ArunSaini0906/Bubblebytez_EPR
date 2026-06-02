CREATE TABLE courses (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120),
    department VARCHAR(120),
    duration INTEGER
);

CREATE TABLE subjects (
    id SERIAL PRIMARY KEY,
    course_id INTEGER REFERENCES courses(id),
    name VARCHAR(120),
    credits INTEGER
);