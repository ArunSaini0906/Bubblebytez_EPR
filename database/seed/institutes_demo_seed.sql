-- Bubblebytez large production demo seed.
-- Exact login credentials created by this seed:
-- Platform super admin: admin@bubblebytez.local / Platform@123
-- Delhi institute admin: admin1.delhi@bubblebytez.local / Admin@123
-- Delhi teacher: teacher1.delhi@bubblebytez.local / Teacher@123
-- Delhi student: student01a01.delhi@bubblebytez.local / Student@123
-- Delhi parent shared by first two students: parent0001.delhi@bubblebytez.local / Parent@123
-- Delhi librarian: librarian1.delhi@bubblebytez.local / Library@123
-- Delhi accountant: accountant.delhi@bubblebytez.local / Account@123
-- Delhi HR: hr.delhi@bubblebytez.local / Hr@123
-- Delhi transport manager: transportmanager.delhi@bubblebytez.local / Transport@123
-- Delhi staff: receptionist.delhi@bubblebytez.local / Staff@123
-- Scale: 15 institutes, 1,000-1,500 students per institute, classes 1-10,
-- 4 sections per class, 15-20 teacher users, 15-20 staff users, and 15-20 assets per institute.
-- The seed is guarded by seed_runs so Docker restarts do not wipe and recreate data.

BEGIN;

CREATE TABLE IF NOT EXISTS seed_runs (
  id SERIAL PRIMARY KEY,
  seed_key VARCHAR(120) UNIQUE NOT NULL,
  description TEXT,
  metadata JSONB NOT NULL DEFAULT '{}',
  completed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

COMMIT;

SELECT CASE
  WHEN EXISTS (
    SELECT 1
    FROM seed_runs
    WHERE seed_key = 'institutes_15_varied_indian_2026_27'
  )
  THEN 'false'
  ELSE 'true'
END AS should_seed
\gset

\if :should_seed
BEGIN;

ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(20);
ALTER TABLE users ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);
ALTER TABLE users ADD COLUMN IF NOT EXISTS location VARCHAR(255);
ALTER TABLE users ADD COLUMN IF NOT EXISTS active BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE schools ADD COLUMN IF NOT EXISTS board VARCHAR(80);
ALTER TABLE schools ADD COLUMN IF NOT EXISTS academic_year VARCHAR(40);
ALTER TABLE schools ADD COLUMN IF NOT EXISTS subscription_plan VARCHAR(40);
ALTER TABLE schools ADD COLUMN IF NOT EXISTS subscription_status VARCHAR(30);
ALTER TABLE schools ADD COLUMN IF NOT EXISTS active BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE schools ADD COLUMN IF NOT EXISTS logo_url VARCHAR(500);
ALTER TABLE schools ADD COLUMN IF NOT EXISTS lat DOUBLE PRECISION;
ALTER TABLE schools ADD COLUMN IF NOT EXISTS lng DOUBLE PRECISION;
ALTER TABLE sections ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id);

CREATE TABLE IF NOT EXISTS student_attendance (
  id SERIAL PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  student_id INTEGER NOT NULL REFERENCES students(id),
  section_id INTEGER REFERENCES sections(id),
  attendance_date DATE NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'present',
  source VARCHAR(40) NOT NULL DEFAULT 'seed',
  recorded_by INTEGER REFERENCES users(id),
  created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_student_attendance_day UNIQUE (school_id, student_id, attendance_date)
);

CREATE TABLE IF NOT EXISTS payment_transactions (
  id SERIAL PRIMARY KEY,
  school_id INTEGER NOT NULL REFERENCES schools(id),
  student_fee_id INTEGER NOT NULL REFERENCES student_fees(id),
  student_id INTEGER NOT NULL REFERENCES students(id),
  initiated_by_user_id INTEGER REFERENCES users(id),
  gateway VARCHAR(40) NOT NULL DEFAULT 'demo',
  gateway_order_id VARCHAR(120) NOT NULL UNIQUE,
  gateway_payment_id VARCHAR(120),
  gateway_signature VARCHAR(255),
  amount NUMERIC(12, 2) NOT NULL,
  currency VARCHAR(8) NOT NULL DEFAULT 'INR',
  status VARCHAR(20) NOT NULL DEFAULT 'initiated',
  receipt_number VARCHAR(80) UNIQUE,
  invoice_number VARCHAR(80),
  receipt_pdf_path VARCHAR(500),
  raw_payload JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
  verified_at TIMESTAMPTZ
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

DO $cleanup$
DECLARE
  demo_school_ids INTEGER[];
BEGIN
  SELECT array_agg(id)
  INTO demo_school_ids
  FROM schools
  WHERE name IN (
    'DAV Central School',
    'Mumbai Public School',
    'Bumbai Public School',
    'Global International School',
    'Silicon Valley School',
    'Sunshine Public School',
    'Riverdale Academy',
    'Greenfield High School',
    'Heritage International School',
    'Lotus Valley School',
    'Coastal Academy',
    'Mountain View School',
    'Sunrise Public School',
    'Knowledge Park School',
    'Eastern Heights School',
    'Western Valley Academy',
    'Central City School',
    'Royal Public School',
    'Starlight Academy',
    'Blue Ridge School',
    'Harmony International School'
  )
  OR id IN (
    SELECT DISTINCT school_id
    FROM users
    WHERE email LIKE '%@bubblebytez.local'
      AND school_id IS NOT NULL
  );

  IF demo_school_ids IS NULL THEN
    demo_school_ids := ARRAY[]::INTEGER[];
  END IF;

  IF to_regclass('audit_logs') IS NOT NULL THEN
    UPDATE audit_logs
    SET user_id = NULL,
        school_id = NULL
    WHERE school_id = ANY(demo_school_ids)
       OR user_id IN (SELECT id FROM users WHERE email LIKE '%@bubblebytez.local');
  END IF;

  IF to_regclass('payments') IS NOT NULL THEN
    EXECUTE 'DELETE FROM payments WHERE invoice_id IN (SELECT id FROM invoices WHERE student_id IN (SELECT id FROM students WHERE school_id = ANY($1)))'
    USING demo_school_ids;
  END IF;
  IF to_regclass('payment_transactions') IS NOT NULL THEN
    EXECUTE 'DELETE FROM payment_transactions WHERE school_id = ANY($1)'
    USING demo_school_ids;
  END IF;
  IF to_regclass('invoices') IS NOT NULL THEN
    EXECUTE 'DELETE FROM invoices WHERE student_id IN (SELECT id FROM students WHERE school_id = ANY($1))'
    USING demo_school_ids;
  END IF;
  IF to_regclass('fee_structure') IS NOT NULL THEN
    EXECUTE 'DELETE FROM fee_structure WHERE course_id IN (SELECT id FROM courses WHERE school_id = ANY($1))'
    USING demo_school_ids;
  END IF;
  IF to_regclass('attendance_logs') IS NOT NULL THEN
    EXECUTE 'DELETE FROM attendance_logs WHERE student_id IN (SELECT id FROM students WHERE school_id = ANY($1))'
    USING demo_school_ids;
  END IF;
  IF to_regclass('attendance') IS NOT NULL THEN
    EXECUTE 'DELETE FROM attendance WHERE student_id IN (SELECT id FROM students WHERE school_id = ANY($1)) OR class_id IN (SELECT id FROM classes WHERE school_id = ANY($1))'
    USING demo_school_ids;
  END IF;
  IF to_regclass('teachers') IS NOT NULL THEN
    EXECUTE 'DELETE FROM teachers WHERE user_id IN (SELECT id FROM users WHERE school_id = ANY($1) OR email LIKE ''%@bubblebytez.local'')'
    USING demo_school_ids;
  END IF;

  DELETE FROM report_cards WHERE school_id = ANY(demo_school_ids);
  DELETE FROM marks WHERE school_id = ANY(demo_school_ids);
  DELETE FROM student_attendance WHERE school_id = ANY(demo_school_ids);
  DELETE FROM exams WHERE school_id = ANY(demo_school_ids);
  DELETE FROM student_fees WHERE school_id = ANY(demo_school_ids);
  DELETE FROM expenses WHERE school_id = ANY(demo_school_ids);
  DELETE FROM assets WHERE school_id = ANY(demo_school_ids);
  DELETE FROM scholarships WHERE school_id = ANY(demo_school_ids);
  DELETE FROM ai_predictions WHERE school_id = ANY(demo_school_ids);
  DELETE FROM analytics_events WHERE school_id = ANY(demo_school_ids);
  DELETE FROM student_locations WHERE school_id = ANY(demo_school_ids)
     OR user_id IN (SELECT id FROM users WHERE school_id = ANY(demo_school_ids) OR email LIKE '%@bubblebytez.local');
  DELETE FROM homework WHERE school_id = ANY(demo_school_ids);
  DELETE FROM exam_schedules WHERE school_id = ANY(demo_school_ids);
  DELETE FROM timetables WHERE school_id = ANY(demo_school_ids);
  DELETE FROM notifications WHERE school_id = ANY(demo_school_ids);
  DELETE FROM issue_return WHERE school_id = ANY(demo_school_ids);
  DELETE FROM book_inventory WHERE school_id = ANY(demo_school_ids);
  DELETE FROM staff_salary WHERE school_id = ANY(demo_school_ids);
  DELETE FROM staff_attendance WHERE school_id = ANY(demo_school_ids);
  DELETE FROM staff_tasks WHERE school_id = ANY(demo_school_ids);
  DELETE FROM leave_requests WHERE school_id = ANY(demo_school_ids);
  DELETE FROM staff_profiles WHERE school_id = ANY(demo_school_ids);
  DELETE FROM optimized_routes WHERE school_id = ANY(demo_school_ids);
  DELETE FROM transport_routes WHERE school_id = ANY(demo_school_ids);
  DELETE FROM progress WHERE school_id = ANY(demo_school_ids)
     OR user_id IN (SELECT id FROM users WHERE school_id = ANY(demo_school_ids) OR email LIKE '%@bubblebytez.local');
  DELETE FROM enrollments WHERE school_id = ANY(demo_school_ids)
     OR user_id IN (SELECT id FROM users WHERE school_id = ANY(demo_school_ids) OR email LIKE '%@bubblebytez.local');
  DELETE FROM courses WHERE school_id = ANY(demo_school_ids)
     OR teacher_id IN (SELECT id FROM users WHERE school_id = ANY(demo_school_ids) OR email LIKE '%@bubblebytez.local');
  DELETE FROM students WHERE school_id = ANY(demo_school_ids)
     OR user_id IN (SELECT id FROM users WHERE school_id = ANY(demo_school_ids) OR email LIKE '%@bubblebytez.local');
  DELETE FROM sections WHERE class_id IN (SELECT id FROM classes WHERE school_id = ANY(demo_school_ids));
  DELETE FROM classes WHERE school_id = ANY(demo_school_ids);
  DELETE FROM academic_years WHERE school_id = ANY(demo_school_ids);
  DELETE FROM app_settings WHERE school_id = ANY(demo_school_ids);
  DELETE FROM grading_rules WHERE school_id = ANY(demo_school_ids);
  DELETE FROM users WHERE school_id = ANY(demo_school_ids) OR email LIKE '%@bubblebytez.local';
  DELETE FROM schools WHERE id = ANY(demo_school_ids);
END;
$cleanup$;

DO $reset_sequences$
DECLARE
  seq_record RECORD;
  max_id_value BIGINT;
BEGIN
  FOR seq_record IN
    SELECT
      table_schema,
      table_name,
      column_name,
      pg_get_serial_sequence(format('%I.%I', table_schema, table_name), column_name) AS sequence_name
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND column_default LIKE 'nextval(%'
  LOOP
    IF seq_record.sequence_name IS NOT NULL THEN
      EXECUTE format(
        'SELECT COALESCE(MAX(%I), 0) FROM %I.%I',
        seq_record.column_name,
        seq_record.table_schema,
        seq_record.table_name
      )
      INTO max_id_value;

      IF max_id_value = 0 THEN
        EXECUTE format('ALTER SEQUENCE %s RESTART WITH 1', seq_record.sequence_name::REGCLASS);
      ELSE
        EXECUTE format('SELECT setval(%L::regclass, %s, true)', seq_record.sequence_name, max_id_value);
      END IF;
    END IF;
  END LOOP;
END;
$reset_sequences$;

DO $seed$
DECLARE
  school_row RECORD;
  staff_row RECORD;
  school_id_value INTEGER;
  class_id_value INTEGER;
  section_id_value INTEGER;
  user_id_value INTEGER;
  parent_user_id_value INTEGER;
  staff_profile_id_value INTEGER;
  exam_id_value INTEGER;
  student_id_value INTEGER;
  fee_id_value INTEGER;
  class_name_value TEXT;
  section_name_value TEXT;
  roll_value INTEGER;
  section_index_value INTEGER;
  subject_index_value INTEGER;
  teacher_target_value INTEGER;
  staff_target_value INTEGER;
  asset_target_value INTEGER;
  section_student_target_value INTEGER;
  teacher_seq_value INTEGER;
  student_seq_value INTEGER;
  parent_pair_value INTEGER;
  subject_value TEXT;
  student_email TEXT;
  parent_email TEXT;
  student_name TEXT;
  parent_name TEXT;
  admission_number_value TEXT;
  fee_status_value TEXT;
  fee_amount_value NUMERIC;
  month_value TEXT := '2026-04';
  platform_hash TEXT := '$2b$10$azFuoErH4Gu8izQRiKPQBOSs.vCA28CXVsORwaefTGzcWi6/NTLrO';
  admin_hash TEXT := '$2b$10$Nf1cEg9RzkDacceCn2nH/OyAFqIYhFwlznZAGytIMsyHZowml0C1O';
  teacher_hash TEXT := '$2b$10$FtEwxBqZeTyPne1CMhQlkOCtaT0sTHGj4k/QPw0etT6DRxHCYdijW';
  student_hash TEXT := '$2b$10$pxdYz39i1HR8nBFEExWQi.LXSsp/e00IhTACuYCUGWfgLvizLQhfG';
  parent_hash TEXT := '$2b$10$YgNqFgnrK8j3j3F9aZd0suKVJOccZ48M0KNRA.N4PrlLu1jCDJxLq';
  staff_hash TEXT := '$2b$10$FpcERgrBZoIcbuov811xW.fE7qL5yrYT7rl/hKyvRfCdh7EAT/Bz2';
  library_hash TEXT := '$2b$10$iu0qLXiZTbZc5TT7os0D2elFp3mmU.NgsslEU3OK7JuDnGpbxhw.e';
  transport_hash TEXT := '$2b$10$oAAVFAEGhAIKlk..4CSUVO088l8Lzl7RkiYx7klj3zEELKBbfxrsa';
  account_hash TEXT := '$2b$10$Y9sPYHlK7cL22wz3//DBR.FMg.YL1Ob51o1WtqfGcIsRyZdhqnTL2';
  hr_hash TEXT := '$2b$10$zriqyqGRoS22R9BpKjKTOemytxorYIb8z6RB0e3.Krwh1Lf5CvMfW';
  subjects TEXT[] := ARRAY['Mathematics', 'English', 'Science', 'Computer Science', 'Social Science', 'Hindi', 'Physics', 'Chemistry'];
  first_names TEXT[] := ARRAY[
    'Aarav', 'Vivaan', 'Aditya', 'Arjun', 'Kabir', 'Ishaan', 'Rohan', 'Reyansh', 'Vihaan', 'Atharv',
    'Ayaan', 'Kunal', 'Nikhil', 'Sarthak', 'Harsh', 'Dev', 'Rahul', 'Rohit', 'Aman', 'Yash',
    'Manav', 'Dhruv', 'Kartik', 'Mohit', 'Varun', 'Ananya', 'Aadhya', 'Anika', 'Diya', 'Isha',
    'Meera', 'Saanvi', 'Riya', 'Kiara', 'Nandini', 'Kavya', 'Tara', 'Aditi', 'Avni', 'Prisha',
    'Siya', 'Tanvi', 'Pihu', 'Neha', 'Shruti', 'Simran', 'Sneha', 'Pooja', 'Priya', 'Manya'
  ];
  surnames TEXT[] := ARRAY[
    'Sharma', 'Mehta', 'Rao', 'Singh', 'Kapoor', 'Verma', 'Iyer', 'Nair', 'Das', 'Joshi',
    'Khan', 'Patel', 'Gupta', 'Bose', 'Menon', 'Reddy', 'Pillai', 'Chopra', 'Malhotra', 'Kulkarni',
    'Chatterjee', 'Banerjee', 'Mukherjee', 'Agarwal', 'Jain', 'Bansal', 'Saxena', 'Mishra', 'Tiwari', 'Pandey',
    'Yadav', 'Chauhan', 'Thakur', 'Shetty', 'Hegde', 'Gowda', 'Naidu', 'Subramanian', 'Krishnan', 'Desai',
    'Trivedi', 'Srinivasan', 'Bhattacharya', 'Dutta', 'Sethi', 'Arora', 'Gill', 'Sandhu', 'Bhatia', 'Sood'
  ];
  blood_groups TEXT[] := ARRAY['A+', 'B+', 'O+', 'AB+', 'A-', 'B-', 'O-', 'AB-'];
BEGIN
  INSERT INTO users (role, school_id, name, email, password_hash, location, active)
  VALUES ('SUPER_ADMIN', NULL, 'System Super Admin', 'admin@bubblebytez.local', platform_hash, 'Platform', TRUE)
  ON CONFLICT (email) DO UPDATE
  SET role = EXCLUDED.role,
      school_id = NULL,
      name = EXCLUDED.name,
      location = EXCLUDED.location,
      active = TRUE;

  FOR school_row IN
    SELECT *
    FROM (
      VALUES
        (1, 'DAV Central School', 'Connaught Place', 'Delhi', 'delhi', 28.6315::DOUBLE PRECISION, 77.2167::DOUBLE PRECISION, 'CBSE'),
        (2, 'Mumbai Public School', 'Bandra West', 'Mumbai', 'mumbai', 19.0607::DOUBLE PRECISION, 72.8362::DOUBLE PRECISION, 'ICSE'),
        (3, 'Global International School', 'Koramangala', 'Bengaluru', 'bengaluru', 12.9352::DOUBLE PRECISION, 77.6245::DOUBLE PRECISION, 'CBSE'),
        (4, 'Silicon Valley School', 'Salt Lake', 'Kolkata', 'kolkata', 22.5726::DOUBLE PRECISION, 88.4330::DOUBLE PRECISION, 'CBSE'),
        (5, 'Sunshine Public School', 'Adyar', 'Chennai', 'chennai', 13.0012::DOUBLE PRECISION, 80.2565::DOUBLE PRECISION, 'CBSE'),
        (6, 'Riverdale Academy', 'Gachibowli', 'Hyderabad', 'hyderabad', 17.4401::DOUBLE PRECISION, 78.3489::DOUBLE PRECISION, 'CBSE'),
        (7, 'Greenfield High School', 'Koregaon Park', 'Pune', 'pune', 18.5362::DOUBLE PRECISION, 73.8938::DOUBLE PRECISION, 'ICSE'),
        (8, 'Heritage International School', 'Vaishali Nagar', 'Jaipur', 'jaipur', 26.9124::DOUBLE PRECISION, 75.7873::DOUBLE PRECISION, 'CBSE'),
        (9, 'Lotus Valley School', 'Gomti Nagar', 'Lucknow', 'lucknow', 26.8467::DOUBLE PRECISION, 80.9462::DOUBLE PRECISION, 'CBSE'),
        (10, 'Coastal Academy', 'Marine Drive', 'Kochi', 'kochi', 9.9674::DOUBLE PRECISION, 76.2458::DOUBLE PRECISION, 'State Board'),
        (11, 'Mountain View School', 'Rajpur Road', 'Dehradun', 'dehradun', 30.3256::DOUBLE PRECISION, 78.0437::DOUBLE PRECISION, 'CBSE'),
        (12, 'Sunrise Public School', 'Navrangpura', 'Ahmedabad', 'ahmedabad', 23.0225::DOUBLE PRECISION, 72.5714::DOUBLE PRECISION, 'CBSE'),
        (13, 'Knowledge Park School', 'Arera Colony', 'Bhopal', 'bhopal', 23.2599::DOUBLE PRECISION, 77.4126::DOUBLE PRECISION, 'CBSE'),
        (14, 'Eastern Heights School', 'Dispur', 'Guwahati', 'guwahati', 26.1445::DOUBLE PRECISION, 91.7362::DOUBLE PRECISION, 'CBSE'),
        (15, 'Western Valley Academy', 'Adajan', 'Surat', 'surat', 21.1702::DOUBLE PRECISION, 72.8311::DOUBLE PRECISION, 'ICSE')
    ) AS schools(sort_order, name, address, city, slug, lat, lng, board)
  LOOP
    INSERT INTO schools (
      name, address, city, board, academic_year, subscription_plan, subscription_status, active, logo_url, lat, lng
    )
    VALUES (
      school_row.name,
      school_row.address,
      school_row.city,
      school_row.board,
      '2026-27',
      'enterprise',
      'active',
      TRUE,
      '/assets/logo.png',
      school_row.lat,
      school_row.lng
    )
    ON CONFLICT (name) DO UPDATE
    SET address = EXCLUDED.address,
        city = EXCLUDED.city,
        board = EXCLUDED.board,
        academic_year = EXCLUDED.academic_year,
        subscription_plan = EXCLUDED.subscription_plan,
        subscription_status = EXCLUDED.subscription_status,
        active = TRUE,
        logo_url = EXCLUDED.logo_url,
        lat = EXCLUDED.lat,
        lng = EXCLUDED.lng
    RETURNING id INTO school_id_value;

    teacher_target_value := 15 + ((school_row.sort_order - 1) % 6);
    staff_target_value := 15 + ((school_row.sort_order + 2) % 6);
    asset_target_value := 15 + ((school_row.sort_order + 4) % 6);

    INSERT INTO academic_years (school_id, name, starts_on, ends_on, is_active)
    SELECT school_id_value, '2026-27', DATE '2026-04-01', DATE '2027-03-31', TRUE
    WHERE NOT EXISTS (
      SELECT 1 FROM academic_years WHERE school_id = school_id_value AND name = '2026-27'
    );

    INSERT INTO app_settings (school_id, key, value)
    VALUES
      (
        school_id_value,
        'branding',
        jsonb_build_object('logoUrl', '/assets/logo.png', 'bannerUrl', '/assets/banner.png', 'primaryColor', '#246BFE', 'accentColor', '#10B981')
      ),
      (
        school_id_value,
        'grading_system',
        jsonb_build_object('type', 'percentage-gpa', 'passingPercentage', 40)
      ),
      (
        school_id_value,
        'roles_permissions',
        jsonb_build_object(
          'ADMIN', jsonb_build_array('users:write', 'academics:write', 'finance:write', 'payroll:write', 'settings:write'),
          'TEACHER', jsonb_build_array('homework:write', 'marks:write', 'report_cards:generate'),
          'STUDENT', jsonb_build_array('portal:self'),
          'PARENT', jsonb_build_array('portal:child'),
          'LIBRARIAN', jsonb_build_array('library:write'),
          'TRANSPORT_MANAGER', jsonb_build_array('transport:write'),
          'ACCOUNTANT', jsonb_build_array('finance:write'),
          'HR', jsonb_build_array('staff:write')
        )
      )
    ON CONFLICT (school_id, key) DO UPDATE SET value = EXCLUDED.value;

    INSERT INTO grading_rules (school_id, grade, min_percentage, max_percentage, gpa_value, remarks)
    VALUES
      (school_id_value, 'A+', 90, 100, 10.0, 'Outstanding'),
      (school_id_value, 'A', 80, 89.99, 9.0, 'Excellent'),
      (school_id_value, 'B+', 70, 79.99, 8.0, 'Very good'),
      (school_id_value, 'B', 60, 69.99, 7.0, 'Good'),
      (school_id_value, 'C', 50, 59.99, 6.0, 'Needs practice'),
      (school_id_value, 'D', 40, 49.99, 5.0, 'Improvement required'),
      (school_id_value, 'F', 0, 39.99, 0.0, 'At risk')
    ON CONFLICT (school_id, grade) DO UPDATE
    SET min_percentage = EXCLUDED.min_percentage,
        max_percentage = EXCLUDED.max_percentage,
        gpa_value = EXCLUDED.gpa_value,
        remarks = EXCLUDED.remarks;

    FOR roll_value IN 1..2 LOOP
      INSERT INTO users (role, school_id, name, email, password_hash, location, active)
      VALUES (
        'ADMIN',
        school_id_value,
        CASE roll_value WHEN 1 THEN 'Institute Admin ' || school_row.city ELSE 'Vice Admin ' || school_row.city END,
        format('admin%s.%s@bubblebytez.local', roll_value, school_row.slug),
        admin_hash,
        school_row.city,
        TRUE
      )
      ON CONFLICT (email) DO UPDATE
      SET role = EXCLUDED.role, school_id = EXCLUDED.school_id, name = EXCLUDED.name,
          location = EXCLUDED.location, active = TRUE;
    END LOOP;

    FOR roll_value IN 1..teacher_target_value LOOP
      subject_index_value := ((roll_value - 1) % array_length(subjects, 1)) + 1;
      subject_value := subjects[subject_index_value];
      teacher_seq_value := roll_value;

      INSERT INTO users (role, school_id, name, email, password_hash, location, active)
      VALUES (
        'TEACHER',
        school_id_value,
        first_names[((roll_value * 3 + school_row.sort_order - 1) % array_length(first_names, 1)) + 1]
          || ' '
          || surnames[((roll_value * 5 + school_row.sort_order - 1) % array_length(surnames, 1)) + 1],
        format('teacher%s.%s@bubblebytez.local', teacher_seq_value, school_row.slug),
        teacher_hash,
        subject_value,
        TRUE
      )
      ON CONFLICT (email) DO UPDATE
      SET role = EXCLUDED.role, school_id = EXCLUDED.school_id, name = EXCLUDED.name,
          location = EXCLUDED.location, active = TRUE
      RETURNING id INTO user_id_value;

      INSERT INTO staff_profiles (user_id, school_id, department, designation, employee_code, base_salary, active)
      VALUES (
        user_id_value,
        school_id_value,
        'Academics',
        subject_value || ' Teacher',
        format('BBZ-%s-T%s', upper(school_row.slug), lpad(roll_value::TEXT, 2, '0')),
        42000 + (roll_value * 650) + (school_row.sort_order * 475),
        TRUE
      )
      ON CONFLICT (user_id) DO UPDATE
      SET school_id = EXCLUDED.school_id,
          department = EXCLUDED.department,
          designation = EXCLUDED.designation,
          employee_code = EXCLUDED.employee_code,
          base_salary = EXCLUDED.base_salary,
          active = TRUE
      RETURNING id INTO staff_profile_id_value;

      INSERT INTO staff_salary (staff_id, school_id, month, gross_amount, deductions, net_amount, status)
      VALUES (
        staff_profile_id_value,
        school_id_value,
        month_value,
        42000 + (roll_value * 650) + (school_row.sort_order * 475),
        round((42000 + (roll_value * 650) + (school_row.sort_order * 475)) * 0.02, 2),
        round((42000 + (roll_value * 650) + (school_row.sort_order * 475)) * 0.98, 2),
        'generated'
      )
      ON CONFLICT (staff_id, month) DO UPDATE
      SET school_id = EXCLUDED.school_id,
          gross_amount = EXCLUDED.gross_amount,
          deductions = EXCLUDED.deductions,
          net_amount = EXCLUDED.net_amount,
          status = EXCLUDED.status;

      INSERT INTO staff_attendance (staff_id, school_id, attendance_date, status)
      VALUES (staff_profile_id_value, school_id_value, DATE '2026-04-01', 'present')
      ON CONFLICT (staff_id, attendance_date) DO UPDATE
      SET school_id = EXCLUDED.school_id,
          status = EXCLUDED.status;
    END LOOP;

    FOR subject_index_value IN 1..array_length(subjects, 1) LOOP
      subject_value := subjects[subject_index_value];

      INSERT INTO courses (school_id, title, teacher_id)
      SELECT school_id_value, subject_value || ' 2026-27', users.id
      FROM users
      WHERE users.email = format('teacher%s.%s@bubblebytez.local', ((subject_index_value - 1) % teacher_target_value) + 1, school_row.slug)
        AND NOT EXISTS (
          SELECT 1
          FROM courses
          WHERE school_id = school_id_value
            AND title = subject_value || ' 2026-27'
        );
    END LOOP;

    FOR staff_row IN
      SELECT *
      FROM (
        VALUES
          (1, 'LIBRARIAN', 'Librarian', 'Library', 'Librarian', 'librarian1', library_hash, 34000::NUMERIC),
          (2, 'ACCOUNTANT', 'Accountant', 'Finance', 'Accountant', 'accountant', account_hash, 36000::NUMERIC),
          (3, 'HR', 'HR Manager', 'Human Resources', 'HR Manager', 'hr', hr_hash, 38000::NUMERIC),
          (4, 'TRANSPORT_MANAGER', 'Transport Manager', 'Transport', 'Transport Manager', 'transportmanager', transport_hash, 37000::NUMERIC),
          (5, 'STAFF', 'Receptionist', 'Administration', 'Receptionist', 'receptionist', staff_hash, 26000::NUMERIC)
      ) AS staff(sort_order, role, name_prefix, department, designation, email_prefix, password_hash, salary)
    LOOP
      INSERT INTO users (role, school_id, name, email, password_hash, location, active)
      VALUES (
        staff_row.role,
        school_id_value,
        first_names[((staff_row.sort_order * 7 + school_row.sort_order - 1) % array_length(first_names, 1)) + 1]
          || ' '
          || surnames[((staff_row.sort_order * 11 + school_row.sort_order - 1) % array_length(surnames, 1)) + 1],
        format('%s.%s@bubblebytez.local', staff_row.email_prefix, school_row.slug),
        staff_row.password_hash,
        staff_row.department,
        TRUE
      )
      ON CONFLICT (email) DO UPDATE
      SET role = EXCLUDED.role, school_id = EXCLUDED.school_id, name = EXCLUDED.name,
          location = EXCLUDED.location, active = TRUE
      RETURNING id INTO user_id_value;

      INSERT INTO staff_profiles (user_id, school_id, department, designation, employee_code, base_salary, active)
      VALUES (
        user_id_value,
        school_id_value,
        staff_row.department,
        staff_row.designation,
        format('BBZ-%s-S%s', upper(school_row.slug), lpad(staff_row.sort_order::TEXT, 2, '0')),
        staff_row.salary + (school_row.sort_order * 350),
        TRUE
      )
      ON CONFLICT (user_id) DO UPDATE
      SET school_id = EXCLUDED.school_id, department = EXCLUDED.department,
          designation = EXCLUDED.designation, employee_code = EXCLUDED.employee_code,
          base_salary = EXCLUDED.base_salary, active = TRUE
      RETURNING id INTO staff_profile_id_value;

      INSERT INTO staff_salary (staff_id, school_id, month, gross_amount, deductions, net_amount, status)
      VALUES (
        staff_profile_id_value,
        school_id_value,
        month_value,
        staff_row.salary + (school_row.sort_order * 350),
        round((staff_row.salary + (school_row.sort_order * 350)) * 0.02, 2),
        round((staff_row.salary + (school_row.sort_order * 350)) * 0.98, 2),
        'generated'
      )
      ON CONFLICT (staff_id, month) DO UPDATE
      SET school_id = EXCLUDED.school_id, gross_amount = EXCLUDED.gross_amount,
          deductions = EXCLUDED.deductions, net_amount = EXCLUDED.net_amount, status = EXCLUDED.status;

      INSERT INTO staff_attendance (staff_id, school_id, attendance_date, status)
      VALUES (staff_profile_id_value, school_id_value, DATE '2026-04-01', 'present')
      ON CONFLICT (staff_id, attendance_date) DO UPDATE SET school_id = EXCLUDED.school_id, status = EXCLUDED.status;
    END LOOP;

    FOR roll_value IN 6..staff_target_value LOOP
      INSERT INTO users (role, school_id, name, email, password_hash, location, active)
      VALUES (
        CASE
          WHEN roll_value % 6 = 0 THEN 'BUS_OPERATOR'
          WHEN roll_value % 6 = 1 THEN 'SECURITY_GUARD'
          WHEN roll_value % 6 = 2 THEN 'STAFF'
          WHEN roll_value % 6 = 3 THEN 'PRINCIPAL'
          WHEN roll_value % 6 = 4 THEN 'MANAGEMENT'
          ELSE 'STAFF'
        END,
        school_id_value,
        first_names[((roll_value * 9 + school_row.sort_order - 1) % array_length(first_names, 1)) + 1]
          || ' '
          || surnames[((roll_value * 13 + school_row.sort_order - 1) % array_length(surnames, 1)) + 1],
        format('staff%s.%s@bubblebytez.local', lpad(roll_value::TEXT, 2, '0'), school_row.slug),
        staff_hash,
        CASE
          WHEN roll_value % 6 = 0 THEN 'Transport'
          WHEN roll_value % 6 = 1 THEN 'Security'
          WHEN roll_value % 6 = 2 THEN 'Student Services'
          WHEN roll_value % 6 = 3 THEN 'Administration'
          WHEN roll_value % 6 = 4 THEN 'Management'
          ELSE 'Operations'
        END,
        TRUE
      )
      ON CONFLICT (email) DO UPDATE
      SET role = EXCLUDED.role, school_id = EXCLUDED.school_id, name = EXCLUDED.name,
          location = EXCLUDED.location, active = TRUE
      RETURNING id INTO user_id_value;

      INSERT INTO staff_profiles (user_id, school_id, department, designation, employee_code, base_salary, active)
      VALUES (
        user_id_value,
        school_id_value,
        CASE
          WHEN roll_value % 6 = 0 THEN 'Transport'
          WHEN roll_value % 6 = 1 THEN 'Security'
          WHEN roll_value % 6 = 2 THEN 'Student Services'
          WHEN roll_value % 6 = 3 THEN 'Administration'
          WHEN roll_value % 6 = 4 THEN 'Management'
          ELSE 'Operations'
        END,
        CASE
          WHEN roll_value % 6 = 0 THEN 'Bus Operator'
          WHEN roll_value % 6 = 1 THEN 'Security Officer'
          WHEN roll_value % 6 = 2 THEN 'Counsellor'
          WHEN roll_value % 6 = 3 THEN 'Principal'
          WHEN roll_value % 6 = 4 THEN 'Operations Manager'
          ELSE 'Office Executive'
        END,
        format('BBZ-%s-S%s', upper(school_row.slug), lpad(roll_value::TEXT, 2, '0')),
        25500 + (roll_value * 725) + (school_row.sort_order * 425),
        TRUE
      )
      ON CONFLICT (user_id) DO UPDATE
      SET school_id = EXCLUDED.school_id, department = EXCLUDED.department,
          designation = EXCLUDED.designation, employee_code = EXCLUDED.employee_code,
          base_salary = EXCLUDED.base_salary, active = TRUE
      RETURNING id INTO staff_profile_id_value;

      INSERT INTO staff_salary (staff_id, school_id, month, gross_amount, deductions, net_amount, status)
      VALUES (
        staff_profile_id_value,
        school_id_value,
        month_value,
        25500 + (roll_value * 725) + (school_row.sort_order * 425),
        round((25500 + (roll_value * 725) + (school_row.sort_order * 425)) * 0.02, 2),
        round((25500 + (roll_value * 725) + (school_row.sort_order * 425)) * 0.98, 2),
        'generated'
      )
      ON CONFLICT (staff_id, month) DO UPDATE
      SET school_id = EXCLUDED.school_id, gross_amount = EXCLUDED.gross_amount,
          deductions = EXCLUDED.deductions, net_amount = EXCLUDED.net_amount, status = EXCLUDED.status;

      INSERT INTO staff_attendance (staff_id, school_id, attendance_date, status)
      VALUES (
        staff_profile_id_value,
        school_id_value,
        DATE '2026-04-01',
        CASE WHEN (roll_value + school_row.sort_order) % 11 = 0 THEN 'leave' ELSE 'present' END
      )
      ON CONFLICT (staff_id, attendance_date) DO UPDATE SET school_id = EXCLUDED.school_id, status = EXCLUDED.status;
    END LOOP;

    INSERT INTO staff_tasks (staff_id, school_id, title, description, status, due_date)
    SELECT
      staff_profiles.id,
      school_id_value,
      '2026-27 session readiness',
      'Prepare assigned workstream for the 2026-27 academic session.',
      CASE WHEN staff_profiles.id % 4 = 0 THEN 'done' ELSE 'open' END,
      DATE '2026-04-10'
    FROM staff_profiles
    WHERE staff_profiles.school_id = school_id_value
      AND NOT EXISTS (
        SELECT 1
        FROM staff_tasks
        WHERE staff_tasks.staff_id = staff_profiles.id
          AND staff_tasks.title = '2026-27 session readiness'
      );

    INSERT INTO leave_requests (staff_id, school_id, starts_on, ends_on, reason, status)
    SELECT
      staff_profiles.id,
      school_id_value,
      DATE '2026-07-15',
      DATE '2026-07-16',
      'Seeded casual leave request for workflow testing.',
      CASE WHEN staff_profiles.id % 3 = 0 THEN 'approved' ELSE 'pending' END
    FROM staff_profiles
    WHERE staff_profiles.school_id = school_id_value
      AND staff_profiles.id % 5 = 0
      AND NOT EXISTS (
        SELECT 1
        FROM leave_requests
        WHERE leave_requests.staff_id = staff_profiles.id
          AND leave_requests.starts_on = DATE '2026-07-15'
      );

    INSERT INTO expenses (
      school_id, category, description, amount, status, vendor_name, invoice_number, expense_date, recorded_by_user_id, metadata_json
    )
    SELECT
      school_id_value,
      item.category,
      item.description,
      round(item.amount * (0.92 + (school_row.sort_order * 0.015)), 2),
      item.status,
      item.vendor,
      format('EXP-%s-%s', upper(school_row.slug), item.sort_order),
      item.expense_date,
      accountant.id,
      jsonb_build_object('seed', true, 'academicYear', '2026-27')
    FROM (
      VALUES
        (1, 'payroll', 'April payroll accrual', 820000::NUMERIC, 'approved', 'Internal Payroll', DATE '2026-04-30'),
        (2, 'utilities', 'Electricity and internet', 64000::NUMERIC, 'approved', 'City Utilities', DATE '2026-04-12'),
        (3, 'maintenance', 'Classroom maintenance', 48000::NUMERIC, 'approved', 'Campus Care', DATE '2026-05-08'),
        (4, 'transport', 'Fuel and service', 72000::NUMERIC, 'approved', 'Metro Fuel Services', DATE '2026-05-18'),
        (5, 'library', 'New books purchase', 36000::NUMERIC, 'approved', 'Academic Books Co', DATE '2026-06-02'),
        (6, 'technology', 'Lab software subscription', 58000::NUMERIC, 'pending', 'Cloud Learning Systems', DATE '2026-06-18')
    ) AS item(sort_order, category, description, amount, status, vendor, expense_date)
    LEFT JOIN users accountant ON accountant.email = format('accountant.%s@bubblebytez.local', school_row.slug)
    WHERE NOT EXISTS (
      SELECT 1 FROM expenses WHERE invoice_number = format('EXP-%s-%s', upper(school_row.slug), item.sort_order)
    );

    FOR class_name_value IN SELECT generate_series(1, 10)::TEXT
    LOOP
      INSERT INTO classes (school_id, name, room, class_teacher_id)
      SELECT school_id_value, class_name_value, format('%s-%s01', upper(school_row.slug), class_name_value), users.id
      FROM users
      WHERE users.email = format('teacher1.%s@bubblebytez.local', school_row.slug)
      ON CONFLICT (school_id, name) DO UPDATE
      SET room = EXCLUDED.room, class_teacher_id = EXCLUDED.class_teacher_id
      RETURNING id INTO class_id_value;

      FOR section_index_value IN 1..4
      LOOP
        section_name_value := chr(64 + section_index_value);
        section_student_target_value := 25 + ((school_row.sort_order + (class_name_value::INTEGER * 2) + (section_index_value * 3)) % 13);

        INSERT INTO sections (school_id, class_id, name, capacity)
        VALUES (school_id_value, class_id_value, section_name_value, section_student_target_value + 3)
        ON CONFLICT (class_id, name) DO UPDATE SET school_id = EXCLUDED.school_id, capacity = EXCLUDED.capacity
        RETURNING id INTO section_id_value;

        FOR roll_value IN 1..section_student_target_value LOOP
          student_seq_value := ((class_name_value::INTEGER - 1) * 160) + ((section_index_value - 1) * 40) + roll_value;
          parent_pair_value := floor((student_seq_value - 1) / 2.0)::INTEGER + 1;
          student_email := format('student%s%s%s.%s@bubblebytez.local', lpad(class_name_value, 2, '0'), lower(section_name_value), lpad(roll_value::TEXT, 2, '0'), school_row.slug);
          parent_email := format('parent%s.%s@bubblebytez.local', lpad(parent_pair_value::TEXT, 4, '0'), school_row.slug);
          student_name := first_names[((student_seq_value + (school_row.sort_order * 7) - 1) % array_length(first_names, 1)) + 1]
            || ' '
            || surnames[((floor(student_seq_value / 50.0)::INTEGER + (student_seq_value * 17) + (class_name_value::INTEGER * 23) + (section_index_value * 31) + (school_row.sort_order * 11) - 1) % array_length(surnames, 1)) + 1];
          parent_name := first_names[((parent_pair_value * 5 + school_row.sort_order - 1) % array_length(first_names, 1)) + 1]
            || ' '
            || surnames[((floor(parent_pair_value / 50.0)::INTEGER + (parent_pair_value * 7) + (school_row.sort_order * 13) - 1) % array_length(surnames, 1)) + 1];
          admission_number_value := format('BBZ-%s-%s%s-%s', upper(school_row.slug), class_name_value, section_name_value, lpad(roll_value::TEXT, 2, '0'));
          fee_status_value := CASE
            WHEN (roll_value + section_index_value + school_row.sort_order) % 13 = 3 THEN 'pending'
            WHEN (roll_value + class_name_value::INTEGER + school_row.sort_order) % 17 = 4 THEN 'partial'
            WHEN (roll_value + section_index_value + class_name_value::INTEGER + school_row.sort_order) % 19 = 5 THEN 'overdue'
            ELSE 'paid'
          END;
          fee_amount_value := 4300 + (class_name_value::INTEGER * 125) + (section_index_value * 40) + (school_row.sort_order * 90);

          INSERT INTO users (role, school_id, name, email, password_hash, location, active)
          VALUES ('STUDENT', school_id_value, student_name, student_email, student_hash, format('%s-%s', class_name_value, section_name_value), TRUE)
          ON CONFLICT (email) DO UPDATE
          SET role = EXCLUDED.role, school_id = EXCLUDED.school_id, name = EXCLUDED.name,
              location = EXCLUDED.location, active = TRUE
          RETURNING id INTO user_id_value;

          SELECT id
          INTO parent_user_id_value
          FROM users
          WHERE email = parent_email;

          IF parent_user_id_value IS NULL THEN
            INSERT INTO users (role, school_id, name, email, password_hash, location, active)
            VALUES ('PARENT', school_id_value, parent_name, parent_email, parent_hash, format('%s-%s', class_name_value, section_name_value), TRUE)
            RETURNING id INTO parent_user_id_value;
          ELSE
            UPDATE users
            SET role = 'PARENT',
                school_id = school_id_value,
                name = parent_name,
                location = format('%s-%s', class_name_value, section_name_value),
                active = TRUE
            WHERE id = parent_user_id_value
            RETURNING id INTO parent_user_id_value;
          END IF;

          INSERT INTO students (
            user_id, school_id, section_id, admission_number, full_name, email, phone, gender, dob,
            parent_name, parent_phone, parent_email, address, blood_group, lat, lng, roll_no,
            attendance, fees_status, academic_status, gpa, enrollment_date, status
          )
          VALUES (
            user_id_value,
            school_id_value,
            section_id_value,
            admission_number_value,
            student_name,
            student_email,
            format('+91 900%s%s', lpad(school_row.sort_order::TEXT, 2, '0'), lpad(student_seq_value::TEXT, 4, '0')),
            CASE WHEN roll_value % 2 = 0 THEN 'Male' ELSE 'Female' END,
            make_date(2020 - class_name_value::INTEGER, ((student_seq_value - 1) % 12) + 1, LEAST(28, ((student_seq_value - 1) % 27) + 1)),
            parent_name,
            format('+91 880%s%s', lpad(school_row.sort_order::TEXT, 2, '0'), lpad(parent_pair_value::TEXT, 4, '0')),
            parent_email,
            format('House %s, %s, %s', 100 + (student_seq_value % 800), school_row.address, school_row.city),
            blood_groups[((student_seq_value - 1) % array_length(blood_groups, 1)) + 1],
            school_row.lat + ((student_seq_value % 60) * 0.001) + (class_name_value::INTEGER * 0.0003),
            school_row.lng + ((student_seq_value % 70) * 0.001),
            roll_value,
            format('%s%%', 68 + ((student_seq_value * 7 + class_name_value::INTEGER + section_index_value + school_row.sort_order) % 31)),
            initcap(fee_status_value),
            'Active',
            to_char(6.5 + ((student_seq_value % 18) * 0.18), 'FM9.0'),
            DATE '2026-04-01',
            'Active'
          )
          ON CONFLICT (admission_number) DO UPDATE
          SET user_id = EXCLUDED.user_id, school_id = EXCLUDED.school_id, section_id = EXCLUDED.section_id,
              full_name = EXCLUDED.full_name, email = EXCLUDED.email, phone = EXCLUDED.phone,
              gender = EXCLUDED.gender, dob = EXCLUDED.dob, parent_name = EXCLUDED.parent_name,
              parent_phone = EXCLUDED.parent_phone, parent_email = EXCLUDED.parent_email,
              address = EXCLUDED.address, blood_group = EXCLUDED.blood_group, lat = EXCLUDED.lat,
              lng = EXCLUDED.lng, roll_no = EXCLUDED.roll_no, attendance = EXCLUDED.attendance,
              fees_status = EXCLUDED.fees_status, academic_status = EXCLUDED.academic_status,
              gpa = EXCLUDED.gpa, enrollment_date = EXCLUDED.enrollment_date, status = EXCLUDED.status
          RETURNING id INTO student_id_value;

          INSERT INTO student_locations (user_id, school_id, lat, lng)
          VALUES (
            user_id_value,
            school_id_value,
            school_row.lat + ((student_seq_value % 60) * 0.001) + (class_name_value::INTEGER * 0.0003),
            school_row.lng + ((student_seq_value % 70) * 0.001)
          )
          ON CONFLICT (user_id) DO UPDATE
          SET school_id = EXCLUDED.school_id, lat = EXCLUDED.lat, lng = EXCLUDED.lng, updated_at = CURRENT_TIMESTAMP;

          INSERT INTO student_fees (student_id, school_id, month, amount, status, payment_mode, paid_at)
          VALUES (
            student_id_value,
            school_id_value,
            month_value,
            fee_amount_value,
            fee_status_value,
            CASE WHEN fee_status_value IN ('paid', 'partial') THEN 'online' ELSE NULL END,
            CASE WHEN fee_status_value = 'paid' THEN CURRENT_TIMESTAMP ELSE NULL END
          )
          ON CONFLICT (student_id, month) DO UPDATE
          SET school_id = EXCLUDED.school_id, amount = EXCLUDED.amount, status = EXCLUDED.status,
              payment_mode = EXCLUDED.payment_mode, paid_at = EXCLUDED.paid_at
          RETURNING id INTO fee_id_value;

          IF fee_status_value IN ('paid', 'partial') THEN
            INSERT INTO payment_transactions (
              school_id, student_fee_id, student_id, initiated_by_user_id, gateway,
              gateway_order_id, gateway_payment_id, gateway_signature, amount, currency,
              status, receipt_number, invoice_number, receipt_pdf_path, raw_payload, verified_at
            )
            VALUES (
              school_id_value,
              fee_id_value,
              student_id_value,
              parent_user_id_value,
              'demo',
              format('DEMO-%s-%s-%s-%s%s%s', school_id_value, class_name_value, section_name_value, lpad(roll_value::TEXT, 2, '0'), month_value, fee_status_value),
              format('pay_demo_%s_%s_%s_%s', school_id_value, class_name_value, section_name_value, roll_value),
              'demo',
              CASE WHEN fee_status_value = 'partial' THEN round(fee_amount_value * 0.5, 2) ELSE fee_amount_value END,
              'INR',
              'verified',
              format('RCPT-%s-%s%s-%s', school_id_value, class_name_value, section_name_value, lpad(roll_value::TEXT, 2, '0')),
              format('INV-%s-%s', school_id_value, fee_id_value),
              format('/finance/payments/%s/receipt.pdf', fee_id_value),
              jsonb_build_object('seed', true, 'status', fee_status_value),
              CURRENT_TIMESTAMP - ((roll_value % 18) || ' days')::INTERVAL
            )
            ON CONFLICT (gateway_order_id) DO UPDATE
            SET amount = EXCLUDED.amount,
                status = EXCLUDED.status,
                gateway_payment_id = EXCLUDED.gateway_payment_id,
                receipt_number = EXCLUDED.receipt_number,
                invoice_number = EXCLUDED.invoice_number,
                raw_payload = EXCLUDED.raw_payload,
                verified_at = EXCLUDED.verified_at;
          END IF;

          INSERT INTO student_attendance (school_id, student_id, section_id, attendance_date, status, source, recorded_by)
          SELECT
            school_id_value,
            student_id_value,
            section_id_value,
            attendance_day::DATE,
            CASE
              WHEN ((student_seq_value + EXTRACT(DOY FROM attendance_day)::INTEGER + school_row.sort_order) % 29) = 0 THEN 'absent'
              WHEN ((student_seq_value + EXTRACT(DOY FROM attendance_day)::INTEGER + section_index_value) % 17) = 0 THEN 'late'
              ELSE 'present'
            END,
            'synthetic_seed',
            user_id_value
          FROM generate_series(DATE '2026-04-01', DATE '2027-03-31', INTERVAL '14 days') AS attendance_day
          ON CONFLICT (school_id, student_id, attendance_date) DO UPDATE
          SET section_id = EXCLUDED.section_id,
              status = EXCLUDED.status,
              source = EXCLUDED.source,
              recorded_by = EXCLUDED.recorded_by;
        END LOOP;

        INSERT INTO timetables (school_id, section_id, day_of_week, period, subject, teacher_id)
        SELECT school_id_value, section_id_value, item.day_name, item.period, item.subject, users.id
        FROM (
          VALUES ('Monday', 1, 'Mathematics'), ('Monday', 2, 'English'), ('Tuesday', 1, 'Science')
        ) AS item(day_name, period, subject)
        JOIN users ON users.email = format('teacher1.%s@bubblebytez.local', school_row.slug)
        WHERE NOT EXISTS (
          SELECT 1 FROM timetables WHERE school_id = school_id_value AND section_id = section_id_value AND day_of_week = item.day_name AND period = item.period
        );

        INSERT INTO homework (school_id, section_id, teacher_id, subject, title, description, due_date)
        SELECT school_id_value, section_id_value, users.id, 'Mathematics', 'Algebra worksheet', 'Complete exercises 1 to 10.', DATE '2026-04-07'
        FROM users
        WHERE users.email = format('teacher1.%s@bubblebytez.local', school_row.slug)
          AND NOT EXISTS (
            SELECT 1 FROM homework WHERE school_id = school_id_value AND section_id = section_id_value AND title = 'Algebra worksheet'
          );

        INSERT INTO exam_schedules (school_id, section_id, subject, exam_date, starts_at)
        SELECT school_id_value, section_id_value, item.subject, item.exam_date, item.starts_at
        FROM (
          VALUES
            ('Mathematics', DATE '2026-09-21', '09:00'),
            ('English', DATE '2026-09-23', '09:00'),
            ('Science', DATE '2026-09-25', '09:00')
        ) AS item(subject, exam_date, starts_at)
        WHERE NOT EXISTS (
          SELECT 1
          FROM exam_schedules
          WHERE school_id = school_id_value
            AND section_id = section_id_value
            AND subject = item.subject
            AND exam_date = item.exam_date
        );

        INSERT INTO exams (school_id, section_id, name, term, academic_year, exam_date, max_marks, status)
        VALUES (school_id_value, section_id_value, 'Term 1 Assessment', 'term-1', '2026-27', DATE '2026-09-30', 100, 'marks_entered')
        ON CONFLICT (school_id, section_id, name, term) DO UPDATE
        SET academic_year = EXCLUDED.academic_year, exam_date = EXCLUDED.exam_date, max_marks = EXCLUDED.max_marks, status = EXCLUDED.status
        RETURNING id INTO exam_id_value;

        FOR student_id_value IN
          SELECT id FROM students WHERE school_id = school_id_value AND section_id = section_id_value ORDER BY roll_no
        LOOP
          FOR subject_value IN SELECT unnest(ARRAY['Mathematics', 'English', 'Science', 'Computer Science', 'Social Science'])
          LOOP
            INSERT INTO marks (school_id, exam_id, student_id, subject, marks_obtained, max_marks, teacher_id, remarks)
            SELECT school_id_value, exam_id_value, student_id_value, subject_value,
                   38 + ((student_id_value + (length(subject_value) * 3) + class_name_value::INTEGER + section_index_value + (school_row.sort_order * 2)) % 61), 100, users.id, 'Auto-seeded mark'
            FROM users
            WHERE users.email = format('teacher1.%s@bubblebytez.local', school_row.slug)
            ON CONFLICT (school_id, exam_id, student_id, subject) DO UPDATE
            SET marks_obtained = EXCLUDED.marks_obtained, max_marks = EXCLUDED.max_marks,
                teacher_id = EXCLUDED.teacher_id, remarks = EXCLUDED.remarks;
          END LOOP;
        END LOOP;
      END LOOP;
    END LOOP;

    INSERT INTO report_cards (
      school_id, exam_id, student_id, total_marks, max_marks, percentage, grade, gpa, cgpa, rank,
      teacher_remarks, attendance_summary, analytics_payload, pdf_path, published_at
    )
    SELECT
      school_id_value,
      aggregated.exam_id,
      aggregated.student_id,
      aggregated.total_marks,
      aggregated.max_marks,
      aggregated.percentage,
      CASE
        WHEN aggregated.percentage >= 90 THEN 'A+'
        WHEN aggregated.percentage >= 80 THEN 'A'
        WHEN aggregated.percentage >= 70 THEN 'B+'
        WHEN aggregated.percentage >= 60 THEN 'B'
        WHEN aggregated.percentage >= 50 THEN 'C'
        WHEN aggregated.percentage >= 40 THEN 'D'
        ELSE 'F'
      END,
      round(aggregated.percentage / 10, 2),
      round(aggregated.percentage / 10, 2),
      dense_rank() OVER (PARTITION BY aggregated.exam_id ORDER BY aggregated.total_marks DESC),
      'Keep practicing consistently.',
      jsonb_build_object('attendance', students.attendance),
      jsonb_build_object('subjectComparison', aggregated.subjects),
      format('/report-cards/%s/%s.pdf', aggregated.exam_id, aggregated.student_id),
      CURRENT_TIMESTAMP
    FROM (
      SELECT
        marks.exam_id,
        marks.student_id,
        sum(marks.marks_obtained) AS total_marks,
        sum(marks.max_marks) AS max_marks,
        round((sum(marks.marks_obtained) / NULLIF(sum(marks.max_marks), 0)) * 100, 2) AS percentage,
        jsonb_agg(jsonb_build_object('subject', marks.subject, 'marks', marks.marks_obtained, 'maxMarks', marks.max_marks) ORDER BY marks.subject) AS subjects
      FROM marks
      JOIN exams ON exams.id = marks.exam_id
      WHERE marks.school_id = school_id_value
        AND exams.name = 'Term 1 Assessment'
      GROUP BY marks.exam_id, marks.student_id
    ) AS aggregated
    JOIN students ON students.id = aggregated.student_id
    ON CONFLICT (school_id, exam_id, student_id) DO UPDATE
    SET total_marks = EXCLUDED.total_marks,
        max_marks = EXCLUDED.max_marks,
        percentage = EXCLUDED.percentage,
        grade = EXCLUDED.grade,
        gpa = EXCLUDED.gpa,
        cgpa = EXCLUDED.cgpa,
        rank = EXCLUDED.rank,
        teacher_remarks = EXCLUDED.teacher_remarks,
        attendance_summary = EXCLUDED.attendance_summary,
        analytics_payload = EXCLUDED.analytics_payload,
        pdf_path = EXCLUDED.pdf_path,
        published_at = EXCLUDED.published_at;

    INSERT INTO enrollments (school_id, user_id, course_id)
    SELECT school_id_value, students.user_id, courses.id
    FROM students
    JOIN courses
      ON courses.school_id = school_id_value
     AND courses.title IN ('Mathematics 2026-27', 'English 2026-27', 'Science 2026-27')
    WHERE students.school_id = school_id_value
      AND students.user_id IS NOT NULL
    ON CONFLICT (user_id, course_id) DO NOTHING;

    INSERT INTO progress (school_id, user_id, course_id, completion)
    SELECT
      school_id_value,
      enrollments.user_id,
      enrollments.course_id,
      35 + ((enrollments.user_id + enrollments.course_id) % 61)
    FROM enrollments
    WHERE enrollments.school_id = school_id_value
    ON CONFLICT (user_id, course_id) DO UPDATE
    SET school_id = EXCLUDED.school_id,
        completion = EXCLUDED.completion,
        updated_at = CURRENT_TIMESTAMP;

    INSERT INTO scholarships (school_id, student_id, name, category, amount, status, academic_year)
    SELECT
      school_id_value,
      students.id,
      CASE WHEN students.roll_no % 2 = 0 THEN 'Academic Merit Grant' ELSE 'Need Support Grant' END,
      CASE WHEN students.roll_no % 2 = 0 THEN 'merit' ELSE 'need_based' END,
      CASE WHEN students.roll_no % 2 = 0 THEN 12000 ELSE 8000 END,
      CASE WHEN students.roll_no % 5 = 0 THEN 'pending' ELSE 'approved' END,
      '2026-27'
    FROM students
    WHERE students.school_id = school_id_value
      AND students.roll_no <= 10
      AND NOT EXISTS (
        SELECT 1
        FROM scholarships
        WHERE scholarships.school_id = school_id_value
          AND scholarships.student_id = students.id
          AND scholarships.academic_year = '2026-27'
      );

    INSERT INTO ai_predictions (
      school_id, subject_type, subject_id, prediction_type, model_name, model_version, score, label, features, prediction_payload
    )
    SELECT
      school_id_value,
      'student',
      students.id::TEXT,
      'dropout_risk',
      'seeded-risk-model',
      '2026.1',
      round(((students.id % 100)::NUMERIC / 100.0), 2)::DOUBLE PRECISION,
      CASE WHEN students.id % 11 = 0 THEN 'watch' ELSE 'stable' END,
      jsonb_build_object('attendance', students.attendance, 'feeStatus', students.fees_status),
      jsonb_build_object('recommendation', 'Counsellor review for watch cases', 'seed', true)
    FROM students
    WHERE students.school_id = school_id_value
      AND students.roll_no <= 20
      AND NOT EXISTS (
        SELECT 1
        FROM ai_predictions
        WHERE ai_predictions.school_id = school_id_value
          AND ai_predictions.subject_type = 'student'
          AND ai_predictions.subject_id = students.id::TEXT
          AND ai_predictions.prediction_type = 'dropout_risk'
      );

    FOR staff_row IN
      SELECT *
      FROM (
        VALUES
          (1, 'Clean Code', 'Robert C. Martin', 'Reference', 12),
          (2, 'Mathematics Today', 'Bubblebytez Academic Board', 'Mathematics', 15),
          (3, 'Indian Geography', 'Bubblebytez Academic Board', 'Social Studies', 10),
          (4, 'Physics Lab Manual', 'Bubblebytez Academic Board', 'Science', 14),
          (5, 'English Reader', 'Bubblebytez Academic Board', 'English', 20)
      ) AS books(sort_order, title, author, category, copies)
    LOOP
      INSERT INTO book_inventory (school_id, isbn, title, author, category, total_copies, available_copies)
      SELECT school_id_value, format('BBZ-%s-B%s', upper(school_row.slug), lpad(staff_row.sort_order::TEXT, 3, '0')),
             staff_row.title, staff_row.author, staff_row.category, staff_row.copies, staff_row.copies
      WHERE NOT EXISTS (
        SELECT 1 FROM book_inventory WHERE school_id = school_id_value AND title = staff_row.title
      );
    END LOOP;

    INSERT INTO issue_return (school_id, book_id, student_id, issued_by, issued_at, due_at, returned_at, fine_amount, status)
    SELECT
      school_id_value,
      books.id,
      students.id,
      librarian.id,
      CURRENT_TIMESTAMP - ((students.roll_no % 21) || ' days')::INTERVAL,
      CURRENT_TIMESTAMP + ((14 - (students.roll_no % 7)) || ' days')::INTERVAL,
      CASE WHEN students.roll_no % 4 = 0 THEN CURRENT_TIMESTAMP - ((students.roll_no % 6) || ' days')::INTERVAL ELSE NULL END,
      CASE WHEN students.roll_no % 17 = 0 THEN 25 ELSE 0 END,
      CASE WHEN students.roll_no % 4 = 0 THEN 'returned' ELSE 'issued' END
    FROM students
    JOIN book_inventory books ON books.school_id = school_id_value
    JOIN users librarian ON librarian.email = format('librarian1.%s@bubblebytez.local', school_row.slug)
    WHERE students.school_id = school_id_value
      AND students.roll_no <= 12
      AND NOT EXISTS (
        SELECT 1 FROM issue_return existing
        WHERE existing.school_id = school_id_value
          AND existing.student_id = students.id
          AND existing.book_id = books.id
      );

    INSERT INTO transport_routes (school_id, vehicle, capacity, cost)
    SELECT
      school_id_value,
      route.vehicle,
      route.capacity + ((school_row.sort_order + route.sort_order) % 5),
      route.cost + (school_row.sort_order * 0.8) + (route.sort_order * 0.4)
    FROM (
      VALUES
        (1, 'BUS-101', 52, 35.0::DOUBLE PRECISION),
        (2, 'BUS-102', 48, 32.0::DOUBLE PRECISION),
        (3, 'BUS-103', 56, 38.0::DOUBLE PRECISION),
        (4, 'BUS-104', 50, 34.0::DOUBLE PRECISION),
        (5, 'BUS-105', 60, 40.0::DOUBLE PRECISION)
    ) AS route(sort_order, vehicle, capacity, cost)
    WHERE NOT EXISTS (
      SELECT 1 FROM transport_routes WHERE school_id = school_id_value AND vehicle = route.vehicle
    );

    INSERT INTO optimized_routes (school_id, route_id, cost, distance, route_payload)
    SELECT
      school_id_value,
      transport_routes.id,
      round((transport_routes.cost * (14 + (school_row.sort_order % 6)))::NUMERIC, 2)::DOUBLE PRECISION,
      9.5 + ((transport_routes.id % 7) * 1.8) + (school_row.sort_order * 0.35),
      jsonb_build_object(
        'stops', jsonb_build_array('Gate 1', school_row.address, 'Market Road', school_row.city || ' Campus'),
        'estimatedOccupancy', LEAST(
          transport_routes.capacity,
          24 + ((school_row.sort_order * 7 + transport_routes.id * 5) % GREATEST(transport_routes.capacity - 23, 1))
        ),
        'academicYear', '2026-27',
        'seed', true
      )
    FROM transport_routes
    WHERE transport_routes.school_id = school_id_value
      AND NOT EXISTS (
        SELECT 1
        FROM optimized_routes
        WHERE optimized_routes.school_id = school_id_value
          AND optimized_routes.route_id = transport_routes.id
      );

    INSERT INTO assets (
      school_id, asset_tag, name, category, location, purchase_date, purchase_cost, current_value,
      depreciation_rate, lifecycle_status, utilization_percent, maintenance_due_on, last_maintenance_on, metadata_json
    )
    SELECT
      school_id_value,
      format('AST-%s-%s', upper(school_row.slug), item.sort_order),
      item.name,
      item.category,
      item.location,
      item.purchase_date,
      item.purchase_cost + (school_row.sort_order * item.sort_order * 1750),
      round((item.purchase_cost + (school_row.sort_order * item.sort_order * 1750)) * (0.76 + (((school_row.sort_order + item.sort_order) % 12) * 0.015)), 2),
      item.depreciation_rate,
      item.status,
      LEAST(99, item.utilization + ((school_row.sort_order + item.sort_order) % 9)),
      item.maintenance_due_on,
      item.last_maintenance_on,
      jsonb_build_object('seed', true, 'academicYear', '2026-27')
    FROM (
      VALUES
        (1, 'Computer Lab Desktop Set', 'technology', 'Computer Lab', DATE '2025-06-15', 850000::NUMERIC, 0.18::DOUBLE PRECISION, 'active', 86::DOUBLE PRECISION, DATE '2026-10-10', DATE '2026-03-30'),
        (2, 'Physics Lab Equipment', 'laboratory', 'Physics Lab', DATE '2025-07-20', 420000::NUMERIC, 0.12::DOUBLE PRECISION, 'active', 74::DOUBLE PRECISION, DATE '2026-11-18', DATE '2026-02-22'),
        (3, 'Chemistry Lab Safety Kit', 'laboratory', 'Chemistry Lab', DATE '2025-07-28', 310000::NUMERIC, 0.13::DOUBLE PRECISION, 'active', 72::DOUBLE PRECISION, DATE '2026-11-24', DATE '2026-02-26'),
        (4, 'Biology Lab Microscopes', 'laboratory', 'Biology Lab', DATE '2025-08-02', 285000::NUMERIC, 0.12::DOUBLE PRECISION, 'active', 76::DOUBLE PRECISION, DATE '2026-12-01', DATE '2026-03-05'),
        (5, 'Library RFID System', 'library', 'Library', DATE '2025-08-05', 260000::NUMERIC, 0.15::DOUBLE PRECISION, 'active', 69::DOUBLE PRECISION, DATE '2026-12-05', DATE '2026-03-12'),
        (6, 'Smart Class Panels', 'classroom', 'Block A', DATE '2025-05-18', 620000::NUMERIC, 0.16::DOUBLE PRECISION, 'active', 91::DOUBLE PRECISION, DATE '2026-09-25', DATE '2026-03-18'),
        (7, 'Sports Ground Equipment', 'sports', 'Sports Ground', DATE '2025-09-10', 180000::NUMERIC, 0.10::DOUBLE PRECISION, 'active', 57::DOUBLE PRECISION, DATE '2026-08-20', DATE '2026-02-15'),
        (8, 'Campus CCTV Network', 'security', 'Campus', DATE '2025-04-11', 310000::NUMERIC, 0.14::DOUBLE PRECISION, 'active', 88::DOUBLE PRECISION, DATE '2026-07-30', DATE '2026-03-28'),
        (9, 'RO Water Plant', 'utilities', 'Utility Block', DATE '2025-04-24', 220000::NUMERIC, 0.11::DOUBLE PRECISION, 'active', 78::DOUBLE PRECISION, DATE '2026-08-12', DATE '2026-03-16'),
        (10, 'Diesel Generator', 'utilities', 'Power Room', DATE '2025-03-15', 540000::NUMERIC, 0.17::DOUBLE PRECISION, 'active', 64::DOUBLE PRECISION, DATE '2026-09-08', DATE '2026-02-20'),
        (11, 'Bus GPS Units', 'transport', 'Transport Office', DATE '2025-05-06', 195000::NUMERIC, 0.20::DOUBLE PRECISION, 'active', 82::DOUBLE PRECISION, DATE '2026-10-18', DATE '2026-03-19'),
        (12, 'Biometric Attendance Devices', 'operations', 'Main Gate', DATE '2025-06-01', 240000::NUMERIC, 0.18::DOUBLE PRECISION, 'active', 84::DOUBLE PRECISION, DATE '2026-09-18', DATE '2026-03-11'),
        (13, 'Projector Set', 'classroom', 'Block B', DATE '2025-07-01', 360000::NUMERIC, 0.16::DOUBLE PRECISION, 'active', 73::DOUBLE PRECISION, DATE '2026-10-05', DATE '2026-02-28'),
        (14, 'Infirmary Equipment', 'health', 'Infirmary', DATE '2025-06-12', 160000::NUMERIC, 0.09::DOUBLE PRECISION, 'active', 61::DOUBLE PRECISION, DATE '2026-11-02', DATE '2026-03-07'),
        (15, 'Music Room Instruments', 'arts', 'Music Room', DATE '2025-08-21', 210000::NUMERIC, 0.10::DOUBLE PRECISION, 'active', 58::DOUBLE PRECISION, DATE '2026-12-11', DATE '2026-03-01'),
        (16, 'Art Studio Furniture', 'arts', 'Art Studio', DATE '2025-09-01', 175000::NUMERIC, 0.08::DOUBLE PRECISION, 'active', 67::DOUBLE PRECISION, DATE '2026-11-14', DATE '2026-02-18'),
        (17, 'UPS Backup System', 'technology', 'Server Room', DATE '2025-04-02', 450000::NUMERIC, 0.18::DOUBLE PRECISION, 'active', 89::DOUBLE PRECISION, DATE '2026-08-28', DATE '2026-03-25'),
        (18, 'Fire Safety Equipment', 'safety', 'Campus', DATE '2025-03-26', 230000::NUMERIC, 0.09::DOUBLE PRECISION, 'maintenance_due', 71::DOUBLE PRECISION, DATE '2026-06-15', DATE '2026-01-21'),
        (19, 'Auditorium Sound System', 'events', 'Auditorium', DATE '2025-10-04', 390000::NUMERIC, 0.14::DOUBLE PRECISION, 'active', 62::DOUBLE PRECISION, DATE '2026-12-20', DATE '2026-03-09'),
        (20, 'Solar Panel Array', 'sustainability', 'Terrace', DATE '2025-02-18', 780000::NUMERIC, 0.10::DOUBLE PRECISION, 'active', 79::DOUBLE PRECISION, DATE '2026-07-12', DATE '2026-03-27')
    ) AS item(sort_order, name, category, location, purchase_date, purchase_cost, depreciation_rate, status, utilization, maintenance_due_on, last_maintenance_on)
    WHERE item.sort_order <= asset_target_value
    ON CONFLICT (asset_tag) DO UPDATE
    SET name = EXCLUDED.name,
        category = EXCLUDED.category,
        location = EXCLUDED.location,
        purchase_date = EXCLUDED.purchase_date,
        purchase_cost = EXCLUDED.purchase_cost,
        current_value = EXCLUDED.current_value,
        depreciation_rate = EXCLUDED.depreciation_rate,
        lifecycle_status = EXCLUDED.lifecycle_status,
        utilization_percent = EXCLUDED.utilization_percent,
        maintenance_due_on = EXCLUDED.maintenance_due_on,
        last_maintenance_on = EXCLUDED.last_maintenance_on,
        metadata_json = EXCLUDED.metadata_json,
        updated_at = CURRENT_TIMESTAMP;

    INSERT INTO notifications (school_id, audience_role, title, body, delivery_status)
    SELECT school_id_value, item.audience_role, item.title, item.body, 'queued'
    FROM (
      VALUES
        ('STUDENT', 'Welcome to Bubblebytez ERP', 'Your timetable, homework, exams, and report cards are available.'),
        ('PARENT', 'Parent portal is ready', 'Parent accounts can view homework, attendance, report cards, and reminders.')
    ) AS item(audience_role, title, body)
    WHERE NOT EXISTS (
      SELECT 1 FROM notifications WHERE school_id = school_id_value AND title = item.title
    );

    INSERT INTO analytics_events (school_id, actor_user_id, event_type, channel, payload)
    SELECT school_id_value, NULL, 'seed.analytics_ready', 'analytics',
           jsonb_build_object(
             'students', count(*),
             'classes', 10,
             'sections', 40,
             'teacherUsers', teacher_target_value,
             'subjects', subjects,
             'otherStaffUsers', staff_target_value,
             'staffProfiles', teacher_target_value + staff_target_value,
             'assets', asset_target_value,
             'attendanceHistory', '2026-04-01_to_2027-03-31_biweekly',
             'parentSharing', 'one_parent_for_each_pair_of_students'
           )
    FROM students
    WHERE students.school_id = school_id_value;
  END LOOP;
END;
$seed$;

INSERT INTO seed_runs (seed_key, description, metadata)
VALUES (
  'institutes_15_varied_indian_2026_27',
  '15 institutes with varied 1000-1500 students, Indian names, 15-20 teachers, 15-20 staff, attendance, marks, finance, assets, and ERP demo data for 2026-27.',
  jsonb_build_object(
    'institutes', 15,
    'studentsPerInstituteRange', jsonb_build_array(1000, 1500),
    'teachersPerInstituteRange', jsonb_build_array(15, 20),
    'staffPerInstituteRange', jsonb_build_array(15, 20),
    'assetsPerInstituteRange', jsonb_build_array(15, 20),
    'academicYear', '2026-27'
  )
)
ON CONFLICT (seed_key) DO UPDATE
SET description = EXCLUDED.description,
    metadata = EXCLUDED.metadata,
    completed_at = CURRENT_TIMESTAMP;

COMMIT;

\else
\echo 'institutes_15_varied_indian_2026_27 already exists; keeping persisted Postgres data unchanged.'
\endif
