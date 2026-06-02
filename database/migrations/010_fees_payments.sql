CREATE TABLE fee_structure (
    id SERIAL PRIMARY KEY,
    course_id INTEGER REFERENCES courses(id),
    amount NUMERIC,
    due_date DATE
);

CREATE TABLE invoices (
    id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(id),
    amount NUMERIC,
    status VARCHAR(30),
    created_at TIMESTAMP
);

CREATE TABLE payments (
    id SERIAL PRIMARY KEY,
    invoice_id INTEGER REFERENCES invoices(id),
    amount NUMERIC,
    method VARCHAR(50),
    paid_at TIMESTAMP
);