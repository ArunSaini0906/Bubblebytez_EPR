CREATE TABLE IF NOT EXISTS schools (
    id SERIAL PRIMARY KEY,
    name VARCHAR(180) UNIQUE NOT NULL,
    address TEXT,
    city VARCHAR(120),
    logo_url VARCHAR(500),
    lat DOUBLE PRECISION,
    lng DOUBLE PRECISION,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO roles(name)
VALUES ('SUPER_ADMIN'), ('ADMIN'), ('TEACHER'), ('STAFF'), ('STUDENT'), ('PARENT'), ('LIBRARIAN')
ON CONFLICT (name) DO NOTHING;

ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(20);
ALTER TABLE users ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE users ADD COLUMN IF NOT EXISTS location VARCHAR(255);

ALTER TABLE courses ADD COLUMN IF NOT EXISTS title VARCHAR(180);
ALTER TABLE courses ADD COLUMN IF NOT EXISTS teacher_id INTEGER REFERENCES users(id);
ALTER TABLE courses ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'courses' AND column_name = 'name'
    ) THEN
        EXECUTE 'UPDATE courses SET title = COALESCE(title, name, ''Untitled Course'') WHERE title IS NULL';
    ELSE
        UPDATE courses SET title = COALESCE(title, 'Untitled Course') WHERE title IS NULL;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS classes (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    name VARCHAR(50) NOT NULL,
    room VARCHAR(50),
    class_teacher_id INTEGER REFERENCES users(id),
    CONSTRAINT uq_classes_school_name UNIQUE (school_id, name)
);

ALTER TABLE classes ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE classes ADD COLUMN IF NOT EXISTS name VARCHAR(50);
ALTER TABLE classes ADD COLUMN IF NOT EXISTS room VARCHAR(50);
ALTER TABLE classes ADD COLUMN IF NOT EXISTS class_teacher_id INTEGER REFERENCES users(id);

CREATE TABLE IF NOT EXISTS sections (
    id SERIAL PRIMARY KEY,
    class_id INTEGER NOT NULL REFERENCES classes(id),
    name VARCHAR(20) NOT NULL,
    capacity INTEGER,
    CONSTRAINT uq_sections_class_name UNIQUE (class_id, name)
);

ALTER TABLE sections ADD COLUMN IF NOT EXISTS class_id INTEGER REFERENCES classes(id);
ALTER TABLE sections ADD COLUMN IF NOT EXISTS name VARCHAR(20);
ALTER TABLE sections ADD COLUMN IF NOT EXISTS capacity INTEGER;

ALTER TABLE students ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE students ADD COLUMN IF NOT EXISTS section_id INTEGER REFERENCES sections(id);
ALTER TABLE students ADD COLUMN IF NOT EXISTS full_name VARCHAR(120);
ALTER TABLE students ADD COLUMN IF NOT EXISTS email VARCHAR(180);
ALTER TABLE students ADD COLUMN IF NOT EXISTS phone VARCHAR(40);
ALTER TABLE students ADD COLUMN IF NOT EXISTS gender VARCHAR(20);
ALTER TABLE students ADD COLUMN IF NOT EXISTS dob DATE;
ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_name VARCHAR(120);
ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_phone VARCHAR(40);
ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_email VARCHAR(180);
ALTER TABLE students ADD COLUMN IF NOT EXISTS address TEXT;
ALTER TABLE students ADD COLUMN IF NOT EXISTS blood_group VARCHAR(10);
ALTER TABLE students ADD COLUMN IF NOT EXISTS lat DOUBLE PRECISION;
ALTER TABLE students ADD COLUMN IF NOT EXISTS lng DOUBLE PRECISION;
ALTER TABLE students ADD COLUMN IF NOT EXISTS roll_no INTEGER;
ALTER TABLE students ADD COLUMN IF NOT EXISTS attendance VARCHAR(20) DEFAULT '0%';
ALTER TABLE students ADD COLUMN IF NOT EXISTS fees_status VARCHAR(20) DEFAULT 'Pending';
ALTER TABLE students ADD COLUMN IF NOT EXISTS academic_status VARCHAR(20) DEFAULT 'Active';
ALTER TABLE students ADD COLUMN IF NOT EXISTS gpa VARCHAR(10) DEFAULT '0.0';

CREATE TABLE IF NOT EXISTS staff_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id),
    school_id INTEGER NOT NULL REFERENCES schools(id),
    department VARCHAR(100) NOT NULL,
    designation VARCHAR(100) NOT NULL,
    employee_code VARCHAR(50) UNIQUE NOT NULL,
    base_salary NUMERIC(12, 2) NOT NULL DEFAULT 0,
    active BOOLEAN NOT NULL DEFAULT TRUE
);

ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id);
ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS course_id INTEGER REFERENCES courses(id);
ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;

CREATE TABLE IF NOT EXISTS staff_salary (
    id SERIAL PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff_profiles(id),
    school_id INTEGER NOT NULL REFERENCES schools(id),
    month VARCHAR(7) NOT NULL,
    gross_amount NUMERIC(12, 2) NOT NULL,
    deductions NUMERIC(12, 2) NOT NULL DEFAULT 0,
    net_amount NUMERIC(12, 2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'generated',
    generated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_staff_salary_month UNIQUE (staff_id, month)
);

CREATE TABLE IF NOT EXISTS student_fees (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id),
    school_id INTEGER NOT NULL REFERENCES schools(id),
    month VARCHAR(7) NOT NULL,
    amount NUMERIC(12, 2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    payment_mode VARCHAR(20),
    paid_at TIMESTAMPTZ,
    CONSTRAINT uq_student_fee_month UNIQUE (student_id, month)
);

CREATE TABLE IF NOT EXISTS book_inventory (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    isbn VARCHAR(40),
    title VARCHAR(180) NOT NULL,
    author VARCHAR(120),
    category VARCHAR(80),
    total_copies INTEGER NOT NULL DEFAULT 1,
    available_copies INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS issue_return (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    book_id INTEGER NOT NULL REFERENCES book_inventory(id),
    student_id INTEGER NOT NULL REFERENCES students(id),
    issued_by INTEGER REFERENCES users(id),
    issued_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    due_at TIMESTAMPTZ NOT NULL,
    returned_at TIMESTAMPTZ,
    fine_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'issued'
);

CREATE TABLE IF NOT EXISTS app_settings (
    id SERIAL PRIMARY KEY,
    school_id INTEGER REFERENCES schools(id),
    key VARCHAR(120) NOT NULL,
    value JSONB NOT NULL DEFAULT '{}',
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_app_settings_school_key UNIQUE (school_id, key)
);

CREATE TABLE IF NOT EXISTS academic_years (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    name VARCHAR(40) NOT NULL,
    starts_on DATE NOT NULL,
    ends_on DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    audience_role VARCHAR(20) NOT NULL,
    title VARCHAR(180) NOT NULL,
    body TEXT NOT NULL,
    delivery_status VARCHAR(20) NOT NULL DEFAULT 'queued',
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE notifications ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE notifications ADD COLUMN IF NOT EXISTS audience_role VARCHAR(20);
ALTER TABLE notifications ADD COLUMN IF NOT EXISTS body TEXT;
ALTER TABLE notifications ADD COLUMN IF NOT EXISTS delivery_status VARCHAR(20) DEFAULT 'queued';

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'notifications' AND column_name = 'message'
    ) THEN
        EXECUTE 'UPDATE notifications SET body = COALESCE(body, message, '''') WHERE body IS NULL';
    ELSE
        UPDATE notifications SET body = COALESCE(body, '') WHERE body IS NULL;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS timetables (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    section_id INTEGER NOT NULL REFERENCES sections(id),
    day_of_week VARCHAR(20) NOT NULL,
    period INTEGER NOT NULL,
    subject VARCHAR(120) NOT NULL,
    teacher_id INTEGER REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS exam_schedules (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    section_id INTEGER NOT NULL REFERENCES sections(id),
    subject VARCHAR(120) NOT NULL,
    exam_date DATE NOT NULL,
    starts_at VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS homework (
    id SERIAL PRIMARY KEY,
    school_id INTEGER NOT NULL REFERENCES schools(id),
    section_id INTEGER NOT NULL REFERENCES sections(id),
    teacher_id INTEGER NOT NULL REFERENCES users(id),
    subject VARCHAR(120) NOT NULL,
    title VARCHAR(180) NOT NULL,
    description TEXT NOT NULL,
    due_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS staff_attendance (
    id SERIAL PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff_profiles(id),
    school_id INTEGER NOT NULL REFERENCES schools(id),
    attendance_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'present',
    CONSTRAINT uq_staff_attendance_day UNIQUE (staff_id, attendance_date)
);

CREATE TABLE IF NOT EXISTS staff_tasks (
    id SERIAL PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff_profiles(id),
    school_id INTEGER NOT NULL REFERENCES schools(id),
    title VARCHAR(180) NOT NULL,
    description TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    due_date DATE
);

CREATE TABLE IF NOT EXISTS leave_requests (
    id SERIAL PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff_profiles(id),
    school_id INTEGER NOT NULL REFERENCES schools(id),
    starts_on DATE NOT NULL,
    ends_on DATE NOT NULL,
    reason TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
);

CREATE INDEX IF NOT EXISTS ix_users_school_role ON users(school_id, role);
CREATE INDEX IF NOT EXISTS ix_classes_school_name ON classes(school_id, name);
CREATE UNIQUE INDEX IF NOT EXISTS uq_classes_school_name ON classes(school_id, name) WHERE school_id IS NOT NULL AND name IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_sections_class_name ON sections(class_id, name);
CREATE UNIQUE INDEX IF NOT EXISTS uq_sections_class_name ON sections(class_id, name) WHERE class_id IS NOT NULL AND name IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_enrollments_user_course ON enrollments(user_id, course_id) WHERE user_id IS NOT NULL AND course_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_students_school_section ON students(school_id, section_id);
CREATE INDEX IF NOT EXISTS ix_students_blood_group ON students(blood_group);
CREATE INDEX IF NOT EXISTS ix_staff_salary_school_month ON staff_salary(school_id, month);
CREATE INDEX IF NOT EXISTS ix_student_fees_school_status ON student_fees(school_id, status);
CREATE INDEX IF NOT EXISTS ix_book_inventory_school_title ON book_inventory(school_id, title);
CREATE INDEX IF NOT EXISTS ix_notifications_school_role ON notifications(school_id, audience_role);
