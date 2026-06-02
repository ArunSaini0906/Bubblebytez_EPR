CREATE TABLE routes (
    id SERIAL PRIMARY KEY,
    route_name VARCHAR(100)
);

CREATE TABLE buses (
    id SERIAL PRIMARY KEY,
    route_id INTEGER REFERENCES routes(id),
    driver_name VARCHAR(100)
);

CREATE TABLE books (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200),
    author VARCHAR(200),
    isbn VARCHAR(50)
);

CREATE TABLE book_issues (
    id SERIAL PRIMARY KEY,
    book_id INTEGER REFERENCES books(id),
    student_id INTEGER REFERENCES students(id),
    issue_date DATE,
    return_date DATE
);