CREATE TABLE IF NOT EXISTS expenses (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    category VARCHAR(80) NOT NULL,
    description TEXT,
    amount NUMERIC(12, 2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'approved',
    vendor_name VARCHAR(160),
    invoice_number VARCHAR(80),
    expense_date DATE NOT NULL,
    recorded_by_user_id INTEGER REFERENCES users(id),
    metadata_json JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS scholarships (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    student_id INTEGER REFERENCES students(id),
    name VARCHAR(140) NOT NULL,
    category VARCHAR(80) NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'approved',
    academic_year VARCHAR(40),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS assets (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    asset_tag VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    category VARCHAR(80) NOT NULL,
    location VARCHAR(160),
    purchase_date DATE,
    purchase_cost NUMERIC(12, 2) NOT NULL DEFAULT 0,
    current_value NUMERIC(12, 2) NOT NULL DEFAULT 0,
    depreciation_rate DOUBLE PRECISION NOT NULL DEFAULT 0.1,
    lifecycle_status VARCHAR(30) NOT NULL DEFAULT 'active',
    utilization_percent DOUBLE PRECISION NOT NULL DEFAULT 0,
    maintenance_due_on DATE,
    last_maintenance_on DATE,
    metadata_json JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS ai_predictions (
    id SERIAL PRIMARY KEY,
    school_id INTEGER REFERENCES schools(id),
    subject_type VARCHAR(80) NOT NULL,
    subject_id VARCHAR(80),
    prediction_type VARCHAR(80) NOT NULL,
    model_name VARCHAR(120) NOT NULL,
    model_version VARCHAR(80) NOT NULL,
    score DOUBLE PRECISION,
    label VARCHAR(40),
    features JSONB NOT NULL DEFAULT '{}',
    prediction_payload JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_expenses_school_date ON expenses(school_id, expense_date);
CREATE INDEX IF NOT EXISTS ix_expenses_school_category ON expenses(school_id, category);
CREATE INDEX IF NOT EXISTS ix_assets_school_category_status ON assets(school_id, category, lifecycle_status);
CREATE INDEX IF NOT EXISTS ix_assets_maintenance_due ON assets(school_id, maintenance_due_on);
CREATE INDEX IF NOT EXISTS ix_scholarships_school_status ON scholarships(school_id, status);
CREATE INDEX IF NOT EXISTS ix_ai_predictions_school_type ON ai_predictions(school_id, prediction_type, created_at);
