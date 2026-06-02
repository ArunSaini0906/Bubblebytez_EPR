ALTER TABLE courses ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE progress ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE student_locations ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);

UPDATE courses
SET school_id = users.school_id
FROM users
WHERE courses.teacher_id = users.id
  AND courses.school_id IS NULL;

UPDATE enrollments
SET school_id = users.school_id
FROM users
WHERE enrollments.user_id = users.id
  AND enrollments.school_id IS NULL;

UPDATE progress
SET school_id = users.school_id
FROM users
WHERE progress.user_id = users.id
  AND progress.school_id IS NULL;

UPDATE student_locations
SET school_id = users.school_id
FROM users
WHERE student_locations.user_id = users.id
  AND student_locations.school_id IS NULL;

CREATE TABLE IF NOT EXISTS exams (
    id SERIAL PRIMARY KEY,
    school_id INTEGER REFERENCES schools(id),
    section_id INTEGER REFERENCES sections(id),
    name VARCHAR(120),
    class_id INTEGER REFERENCES classes(id),
    exam_date DATE
);

CREATE TABLE IF NOT EXISTS marks (
    id SERIAL PRIMARY KEY,
    school_id INTEGER REFERENCES schools(id),
    exam_id INTEGER REFERENCES exams(id),
    student_id INTEGER REFERENCES students(id),
    subject VARCHAR(120),
    marks_obtained NUMERIC(8, 2) NOT NULL DEFAULT 0,
    max_marks NUMERIC(8, 2) NOT NULL DEFAULT 100
);

ALTER TABLE exams ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE exams ADD COLUMN IF NOT EXISTS section_id INTEGER REFERENCES sections(id);
ALTER TABLE exams ADD COLUMN IF NOT EXISTS term VARCHAR(40) NOT NULL DEFAULT 'term-1';
ALTER TABLE exams ADD COLUMN IF NOT EXISTS academic_year VARCHAR(40);
ALTER TABLE exams ADD COLUMN IF NOT EXISTS max_marks NUMERIC(8, 2) NOT NULL DEFAULT 100;
ALTER TABLE exams ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'draft';
ALTER TABLE exams ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;

ALTER TABLE marks ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE marks ADD COLUMN IF NOT EXISTS subject VARCHAR(120);
ALTER TABLE marks ADD COLUMN IF NOT EXISTS marks_obtained NUMERIC(8, 2) NOT NULL DEFAULT 0;
ALTER TABLE marks ADD COLUMN IF NOT EXISTS max_marks NUMERIC(8, 2) NOT NULL DEFAULT 100;
ALTER TABLE marks ADD COLUMN IF NOT EXISTS teacher_id INTEGER REFERENCES users(id);
ALTER TABLE marks ADD COLUMN IF NOT EXISTS remarks TEXT;
ALTER TABLE marks ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE marks ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;

UPDATE exams
SET school_id = classes.school_id
FROM classes
WHERE exams.class_id = classes.id
  AND exams.school_id IS NULL;

UPDATE exams
SET section_id = sections.id
FROM sections
JOIN classes ON classes.id = sections.class_id
WHERE exams.class_id = classes.id
  AND exams.section_id IS NULL;

UPDATE marks
SET school_id = exams.school_id
FROM exams
WHERE marks.exam_id = exams.id
  AND marks.school_id IS NULL;

DO $score_migration$
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name = 'marks' AND column_name = 'score'
  ) THEN
    EXECUTE 'UPDATE marks SET marks_obtained = COALESCE(score, marks_obtained, 0) WHERE marks_obtained IS NULL';
  ELSE
    UPDATE marks SET marks_obtained = COALESCE(marks_obtained, 0) WHERE marks_obtained IS NULL;
  END IF;
END;
$score_migration$;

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
    generated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_report_cards_exam_student UNIQUE (school_id, exam_id, student_id)
);

DO $constraints$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'uq_exams_school_section_term'
  ) THEN
    ALTER TABLE exams ADD CONSTRAINT uq_exams_school_section_term UNIQUE (school_id, section_id, name, term);
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint WHERE conname = 'uq_marks_exam_student_subject'
  ) THEN
    ALTER TABLE marks ADD CONSTRAINT uq_marks_exam_student_subject UNIQUE (school_id, exam_id, student_id, subject);
  END IF;
END;
$constraints$;

CREATE INDEX IF NOT EXISTS ix_courses_school_id ON courses(school_id);
CREATE INDEX IF NOT EXISTS ix_enrollments_school_id ON enrollments(school_id);
CREATE INDEX IF NOT EXISTS ix_progress_school_id ON progress(school_id);
CREATE INDEX IF NOT EXISTS ix_student_locations_school_id ON student_locations(school_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_exams_school_section_term
  ON exams(school_id, section_id, name, term)
  WHERE school_id IS NOT NULL AND section_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_marks_exam_student_subject
  ON marks(school_id, exam_id, student_id, subject)
  WHERE school_id IS NOT NULL AND subject IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_report_cards_school_exam ON report_cards(school_id, exam_id);
