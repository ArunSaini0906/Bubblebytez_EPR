CREATE TABLE payroll (
    id SERIAL PRIMARY KEY,
    teacher_id INTEGER REFERENCES teachers(id),
    salary NUMERIC,
    bonus NUMERIC,
    pay_date DATE
);