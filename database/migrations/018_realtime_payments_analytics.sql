ALTER TABLE sections ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);

UPDATE sections
SET school_id = classes.school_id
FROM classes
WHERE sections.class_id = classes.id
  AND sections.school_id IS NULL;

CREATE TABLE IF NOT EXISTS payment_transactions (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    student_fee_id INTEGER NOT NULL REFERENCES student_fees(id),
    student_id INTEGER NOT NULL REFERENCES students(id),
    initiated_by_user_id INTEGER REFERENCES users(id),
    gateway VARCHAR(40) NOT NULL DEFAULT 'demo',
    gateway_order_id VARCHAR(120) NOT NULL,
    gateway_payment_id VARCHAR(120),
    gateway_signature VARCHAR(255),
    amount NUMERIC(12, 2) NOT NULL,
    currency VARCHAR(8) NOT NULL DEFAULT 'INR',
    status VARCHAR(20) NOT NULL DEFAULT 'initiated',
    receipt_number VARCHAR(80),
    invoice_number VARCHAR(80),
    receipt_pdf_path VARCHAR(500),
    raw_payload JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    verified_at TIMESTAMPTZ,
    CONSTRAINT uq_payment_gateway_order UNIQUE (gateway_order_id),
    CONSTRAINT uq_payment_receipt_number UNIQUE (receipt_number)
);

CREATE TABLE IF NOT EXISTS student_attendance (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    student_id INTEGER NOT NULL REFERENCES students(id),
    section_id INTEGER REFERENCES sections(id),
    attendance_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'present',
    source VARCHAR(40) NOT NULL DEFAULT 'manual',
    recorded_by INTEGER REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_student_attendance_day UNIQUE (school_id, student_id, attendance_date)
);

CREATE TABLE IF NOT EXISTS analytics_events (
    id SERIAL PRIMARY KEY,
    school_id INTEGER REFERENCES schools(id),
    actor_user_id INTEGER REFERENCES users(id),
    event_type VARCHAR(80) NOT NULL,
    channel VARCHAR(40) NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_sections_school_id ON sections(school_id);
CREATE INDEX IF NOT EXISTS ix_payment_transactions_school_status ON payment_transactions(school_id, status);
CREATE INDEX IF NOT EXISTS ix_payment_transactions_fee ON payment_transactions(student_fee_id);
CREATE INDEX IF NOT EXISTS ix_student_attendance_school_date ON student_attendance(school_id, attendance_date);
CREATE INDEX IF NOT EXISTS ix_analytics_events_school_channel ON analytics_events(school_id, channel, created_at);
