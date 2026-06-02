CREATE TABLE student_metrics (
    id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(id),
    attendance_rate NUMERIC,
    avg_score NUMERIC,
    updated_at TIMESTAMP
);

CREATE TABLE risk_scores (
    id SERIAL PRIMARY KEY,
    student_id INTEGER REFERENCES students(id),
    risk_level VARCHAR(20),
    predicted_at TIMESTAMP
);