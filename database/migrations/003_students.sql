CREATE TABLE students (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    admission_number VARCHAR(50) UNIQUE,
    department_id INTEGER REFERENCES departments(id),
    semester INTEGER,
    enrollment_date DATE,
    status VARCHAR(20)
);