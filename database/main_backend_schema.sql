CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  role VARCHAR(20) NOT NULL,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(180) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  location VARCHAR(255),
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_users_role ON users(role);
CREATE INDEX IF NOT EXISTS ix_users_email ON users(email);

CREATE TABLE IF NOT EXISTS courses (
  id SERIAL PRIMARY KEY,
  school_id INTEGER REFERENCES schools(id),
  title VARCHAR(180) NOT NULL,
  teacher_id INTEGER REFERENCES users(id),
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS enrollments (
  id SERIAL PRIMARY KEY,
  school_id INTEGER REFERENCES schools(id),
  user_id INTEGER NOT NULL REFERENCES users(id),
  course_id INTEGER NOT NULL REFERENCES courses(id),
  created_at TIMESTAMPTZ DEFAULT now(),
  CONSTRAINT uq_enrollments_user_course UNIQUE (user_id, course_id)
);

CREATE TABLE IF NOT EXISTS progress (
  id SERIAL PRIMARY KEY,
  school_id INTEGER REFERENCES schools(id),
  user_id INTEGER NOT NULL REFERENCES users(id),
  course_id INTEGER NOT NULL REFERENCES courses(id),
  completion DOUBLE PRECISION NOT NULL DEFAULT 0,
  updated_at TIMESTAMPTZ DEFAULT now(),
  CONSTRAINT uq_progress_user_course UNIQUE (user_id, course_id)
);

CREATE TABLE IF NOT EXISTS transport_routes (
  id SERIAL PRIMARY KEY,
  vehicle VARCHAR(80) NOT NULL,
  capacity INTEGER NOT NULL,
  cost DOUBLE PRECISION NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS student_locations (
  user_id INTEGER PRIMARY KEY REFERENCES users(id),
  school_id INTEGER REFERENCES schools(id),
  lat DOUBLE PRECISION NOT NULL,
  lng DOUBLE PRECISION NOT NULL,
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS exams (
  id SERIAL PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  section_id INTEGER NOT NULL REFERENCES sections(id),
  name VARCHAR(120) NOT NULL,
  term VARCHAR(40) NOT NULL DEFAULT 'term-1',
  academic_year VARCHAR(40),
  exam_date DATE,
  max_marks NUMERIC(8, 2) NOT NULL DEFAULT 100,
  status VARCHAR(20) NOT NULL DEFAULT 'draft',
  created_at TIMESTAMPTZ DEFAULT now(),
  CONSTRAINT uq_exams_school_section_term UNIQUE (school_id, section_id, name, term)
);

CREATE TABLE IF NOT EXISTS marks (
  id SERIAL PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  exam_id INTEGER NOT NULL REFERENCES exams(id),
  student_id INTEGER NOT NULL REFERENCES students(id),
  subject VARCHAR(120) NOT NULL,
  marks_obtained NUMERIC(8, 2) NOT NULL DEFAULT 0,
  max_marks NUMERIC(8, 2) NOT NULL DEFAULT 100,
  teacher_id INTEGER REFERENCES users(id),
  remarks TEXT,
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now(),
  CONSTRAINT uq_marks_exam_student_subject UNIQUE (school_id, exam_id, student_id, subject)
);

CREATE TABLE IF NOT EXISTS grading_rules (
  id SERIAL PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  grade VARCHAR(10) NOT NULL,
  min_percentage NUMERIC(5, 2) NOT NULL,
  max_percentage NUMERIC(5, 2) NOT NULL,
  gpa_value NUMERIC(4, 2) NOT NULL,
  remarks VARCHAR(180),
  CONSTRAINT uq_grading_rules_school_grade UNIQUE (school_id, grade)
);

CREATE TABLE IF NOT EXISTS report_cards (
  id SERIAL PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  exam_id INTEGER NOT NULL REFERENCES exams(id),
  student_id INTEGER NOT NULL REFERENCES students(id),
  total_marks NUMERIC(8, 2) NOT NULL DEFAULT 0,
  max_marks NUMERIC(8, 2) NOT NULL DEFAULT 0,
  percentage NUMERIC(5, 2) NOT NULL DEFAULT 0,
  grade VARCHAR(10) NOT NULL DEFAULT 'NA',
  gpa NUMERIC(4, 2) NOT NULL DEFAULT 0,
  cgpa NUMERIC(4, 2) NOT NULL DEFAULT 0,
  rank INTEGER,
  teacher_remarks TEXT,
  attendance_summary JSONB NOT NULL DEFAULT '{}',
  analytics_payload JSONB NOT NULL DEFAULT '{}',
  pdf_path VARCHAR(500),
  published_at TIMESTAMPTZ,
  generated_at TIMESTAMPTZ DEFAULT now(),
  CONSTRAINT uq_report_cards_exam_student UNIQUE (school_id, exam_id, student_id)
);

CREATE TABLE IF NOT EXISTS optimized_routes (
  id SERIAL PRIMARY KEY,
  route_id INTEGER REFERENCES transport_routes(id),
  cost DOUBLE PRECISION NOT NULL,
  distance DOUBLE PRECISION NOT NULL,
  route_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ DEFAULT now()
);
