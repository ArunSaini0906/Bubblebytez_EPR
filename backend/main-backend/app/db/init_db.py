import logging
from datetime import date, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import engine
from app.models import (
    AcademicYear,
    AnalyticsEvent,
    AppSetting,
    AiPrediction,
    Asset,
    BookInventory,
    Course,
    Enrollment,
    Exam,
    ExamSchedule,
    Expense,
    GradingRule,
    Homework,
    Mark,
    Notification,
    PaymentTransaction,
    Progress,
    ReportCard,
    School,
    SchoolClass,
    Section,
    StaffAttendance,
    StaffProfile,
    StaffSalary,
    Student,
    StudentAttendance,
    StudentFee,
    StudentLocation,
    Scholarship,
    Timetable,
    TransportRoute,
    User,
    UserRole,
)


logger = logging.getLogger(__name__)


def create_schema() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_legacy_columns()


def _ensure_legacy_columns() -> None:
    statements = [
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(20)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS location VARCHAR(255)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS active BOOLEAN NOT NULL DEFAULT TRUE",
        "ALTER TABLE schools ADD COLUMN IF NOT EXISTS board VARCHAR(80)",
        "ALTER TABLE schools ADD COLUMN IF NOT EXISTS academic_year VARCHAR(40)",
        "ALTER TABLE schools ADD COLUMN IF NOT EXISTS subscription_plan VARCHAR(40)",
        "ALTER TABLE schools ADD COLUMN IF NOT EXISTS subscription_status VARCHAR(30)",
        "ALTER TABLE schools ADD COLUMN IF NOT EXISTS active BOOLEAN NOT NULL DEFAULT TRUE",
        "ALTER TABLE transport_routes ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE optimized_routes ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        """
        DO $$
        DECLARE
            first_school_id INTEGER;
        BEGIN
            SELECT id INTO first_school_id FROM schools ORDER BY id LIMIT 1;
            IF first_school_id IS NOT NULL THEN
                UPDATE transport_routes SET school_id = first_school_id WHERE school_id IS NULL;
                UPDATE optimized_routes SET school_id = first_school_id WHERE school_id IS NULL;
            END IF;
        END $$;
        """,
        "ALTER TABLE courses ADD COLUMN IF NOT EXISTS title VARCHAR(180)",
        "ALTER TABLE courses ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE courses ADD COLUMN IF NOT EXISTS teacher_id INTEGER REFERENCES users(id)",
        "ALTER TABLE courses ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        """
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
        """,
        "ALTER TABLE classes ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE classes ADD COLUMN IF NOT EXISTS name VARCHAR(50)",
        "ALTER TABLE classes ADD COLUMN IF NOT EXISTS room VARCHAR(50)",
        "ALTER TABLE classes ADD COLUMN IF NOT EXISTS class_teacher_id INTEGER REFERENCES users(id)",
        "ALTER TABLE sections ADD COLUMN IF NOT EXISTS class_id INTEGER REFERENCES classes(id)",
        "ALTER TABLE sections ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE sections ADD COLUMN IF NOT EXISTS name VARCHAR(20)",
        "ALTER TABLE sections ADD COLUMN IF NOT EXISTS capacity INTEGER",
        """
        UPDATE sections
        SET school_id = classes.school_id
        FROM classes
        WHERE sections.class_id = classes.id
          AND sections.school_id IS NULL
        """,
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS section_id INTEGER REFERENCES sections(id)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS full_name VARCHAR(120)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS email VARCHAR(180)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS phone VARCHAR(40)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS gender VARCHAR(20)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS dob DATE",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_name VARCHAR(120)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_phone VARCHAR(40)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_email VARCHAR(180)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS address TEXT",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS blood_group VARCHAR(10)",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS lat DOUBLE PRECISION",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS lng DOUBLE PRECISION",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS roll_no INTEGER",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS attendance VARCHAR(20) DEFAULT '0%'",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS fees_status VARCHAR(20) DEFAULT 'Pending'",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS academic_status VARCHAR(20) DEFAULT 'Active'",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS gpa VARCHAR(10) DEFAULT '0.0'",
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'Active'",
        "ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)",
        "ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS course_id INTEGER REFERENCES courses(id)",
        "ALTER TABLE enrollments ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE progress ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE student_locations ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        """
        DO $$
        BEGIN
            UPDATE courses SET school_id = users.school_id
            FROM users
            WHERE courses.teacher_id = users.id AND courses.school_id IS NULL;

            UPDATE enrollments SET school_id = users.school_id
            FROM users
            WHERE enrollments.user_id = users.id AND enrollments.school_id IS NULL;

            UPDATE progress SET school_id = users.school_id
            FROM users
            WHERE progress.user_id = users.id AND progress.school_id IS NULL;

            UPDATE student_locations SET school_id = users.school_id
            FROM users
            WHERE student_locations.user_id = users.id AND student_locations.school_id IS NULL;
        END $$;
        """,
        """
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
        )
        """,
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS student_fee_id INTEGER REFERENCES student_fees(id)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS student_id INTEGER REFERENCES students(id)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS initiated_by_user_id INTEGER REFERENCES users(id)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS gateway VARCHAR(40) NOT NULL DEFAULT 'demo'",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS gateway_order_id VARCHAR(120)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS gateway_payment_id VARCHAR(120)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS gateway_signature VARCHAR(255)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS amount NUMERIC(12, 2) NOT NULL DEFAULT 0",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS currency VARCHAR(8) NOT NULL DEFAULT 'INR'",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'initiated'",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS receipt_number VARCHAR(80)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS invoice_number VARCHAR(80)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS receipt_pdf_path VARCHAR(500)",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS raw_payload JSONB NOT NULL DEFAULT '{}'",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS verified_at TIMESTAMPTZ",
        """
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
        )
        """,
        """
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
        )
        """,
        """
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
        )
        """,
        """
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
        )
        """,
        "CREATE INDEX IF NOT EXISTS ix_expenses_school_date ON expenses(school_id, expense_date)",
        "CREATE INDEX IF NOT EXISTS ix_expenses_school_category ON expenses(school_id, category)",
        "CREATE INDEX IF NOT EXISTS ix_assets_school_category_status ON assets(school_id, category, lifecycle_status)",
        "CREATE INDEX IF NOT EXISTS ix_assets_maintenance_due ON assets(school_id, maintenance_due_on)",
        "CREATE INDEX IF NOT EXISTS ix_scholarships_school_status ON scholarships(school_id, status)",
        "CREATE INDEX IF NOT EXISTS ix_ai_predictions_school_type ON ai_predictions(school_id, prediction_type, created_at)",
        """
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
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE exams ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE exams ADD COLUMN IF NOT EXISTS section_id INTEGER REFERENCES sections(id)",
        "ALTER TABLE exams ADD COLUMN IF NOT EXISTS term VARCHAR(40) NOT NULL DEFAULT 'term-1'",
        "ALTER TABLE exams ADD COLUMN IF NOT EXISTS academic_year VARCHAR(40)",
        "ALTER TABLE exams ADD COLUMN IF NOT EXISTS max_marks NUMERIC(8, 2) NOT NULL DEFAULT 100",
        "ALTER TABLE exams ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'draft'",
        "ALTER TABLE exams ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS subject VARCHAR(120)",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS marks_obtained NUMERIC(8, 2) NOT NULL DEFAULT 0",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS max_marks NUMERIC(8, 2) NOT NULL DEFAULT 100",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS teacher_id INTEGER REFERENCES users(id)",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS remarks TEXT",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        "ALTER TABLE marks ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'marks' AND column_name = 'score'
            ) THEN
                EXECUTE 'UPDATE marks SET marks_obtained = COALESCE(marks_obtained, score, 0) WHERE marks_obtained IS NULL OR marks_obtained = 0';
            ELSE
                UPDATE marks SET marks_obtained = COALESCE(marks_obtained, 0)
                WHERE marks_obtained IS NULL;
            END IF;

            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'exams' AND column_name = 'class_id'
            ) THEN
                UPDATE exams SET school_id = classes.school_id
                FROM classes
                WHERE exams.class_id = classes.id AND exams.school_id IS NULL;

                UPDATE exams SET section_id = sections.id
                FROM sections
                JOIN classes ON classes.id = sections.class_id
                WHERE exams.class_id = classes.id AND exams.section_id IS NULL;
            END IF;

            UPDATE exams SET school_id = sections.school_id
            FROM sections
            WHERE exams.section_id = sections.id AND exams.school_id IS NULL;

            UPDATE marks SET school_id = exams.school_id
            FROM exams
            WHERE marks.exam_id = exams.id AND marks.school_id IS NULL;
        END $$;
        """,
        """
        CREATE TABLE IF NOT EXISTS grading_rules (
            id SERIAL PRIMARY KEY,
            school_id INTEGER NOT NULL REFERENCES schools(id),
            grade VARCHAR(10) NOT NULL,
            min_percentage NUMERIC(5, 2) NOT NULL,
            max_percentage NUMERIC(5, 2) NOT NULL,
            gpa_value NUMERIC(4, 2) NOT NULL,
            remarks VARCHAR(180),
            CONSTRAINT uq_grading_rules_school_grade UNIQUE (school_id, grade)
        )
        """,
        """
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
        )
        """,
        """
        DO $$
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
        END $$;
        """,
        "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS audience_role VARCHAR(20)",
        "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS body TEXT",
        "ALTER TABLE notifications ADD COLUMN IF NOT EXISTS delivery_status VARCHAR(20) DEFAULT 'queued'",
        """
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
        )
        """,
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS student_id INTEGER REFERENCES students(id)",
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS section_id INTEGER REFERENCES sections(id)",
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS attendance_date DATE",
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'present'",
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS source VARCHAR(40) NOT NULL DEFAULT 'manual'",
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS recorded_by INTEGER REFERENCES users(id)",
        "ALTER TABLE student_attendance ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        """
        CREATE TABLE IF NOT EXISTS analytics_events (
            id SERIAL PRIMARY KEY,
            school_id INTEGER REFERENCES schools(id),
            actor_user_id INTEGER REFERENCES users(id),
            event_type VARCHAR(80) NOT NULL,
            channel VARCHAR(40) NOT NULL,
            payload JSONB NOT NULL DEFAULT '{}',
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        )
        """,
        "ALTER TABLE analytics_events ADD COLUMN IF NOT EXISTS school_id INTEGER REFERENCES schools(id)",
        "ALTER TABLE analytics_events ADD COLUMN IF NOT EXISTS actor_user_id INTEGER REFERENCES users(id)",
        "ALTER TABLE analytics_events ADD COLUMN IF NOT EXISTS event_type VARCHAR(80)",
        "ALTER TABLE analytics_events ADD COLUMN IF NOT EXISTS channel VARCHAR(40)",
        "ALTER TABLE analytics_events ADD COLUMN IF NOT EXISTS payload JSONB NOT NULL DEFAULT '{}'",
        "ALTER TABLE analytics_events ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP",
        """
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
        """,
        "CREATE INDEX IF NOT EXISTS ix_users_school_role ON users(school_id, role)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_classes_school_name ON classes(school_id, name) WHERE school_id IS NOT NULL AND name IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS ix_sections_school_id ON sections(school_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_sections_class_name ON sections(class_id, name) WHERE class_id IS NOT NULL AND name IS NOT NULL",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_enrollments_user_course ON enrollments(user_id, course_id) WHERE user_id IS NOT NULL AND course_id IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS ix_courses_school_id ON courses(school_id)",
        "CREATE INDEX IF NOT EXISTS ix_enrollments_school_id ON enrollments(school_id)",
        "CREATE INDEX IF NOT EXISTS ix_progress_school_id ON progress(school_id)",
        "CREATE INDEX IF NOT EXISTS ix_student_locations_school_id ON student_locations(school_id)",
        "CREATE INDEX IF NOT EXISTS ix_students_school_section ON students(school_id, section_id)",
        "CREATE INDEX IF NOT EXISTS ix_student_attendance_school_date ON student_attendance(school_id, attendance_date)",
        "CREATE INDEX IF NOT EXISTS ix_payment_transactions_school_status ON payment_transactions(school_id, status)",
        "CREATE INDEX IF NOT EXISTS ix_payment_transactions_fee ON payment_transactions(student_fee_id)",
        "CREATE INDEX IF NOT EXISTS ix_analytics_events_school_channel ON analytics_events(school_id, channel, created_at)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_exams_school_section_term ON exams(school_id, section_id, name, term) WHERE school_id IS NOT NULL AND section_id IS NOT NULL",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_marks_exam_student_subject ON marks(school_id, exam_id, student_id, subject) WHERE school_id IS NOT NULL AND subject IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS ix_report_cards_school_exam ON report_cards(school_id, exam_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_transport_routes_school_vehicle ON transport_routes(school_id, vehicle) WHERE school_id IS NOT NULL",
        "CREATE INDEX IF NOT EXISTS ix_optimized_routes_school_id ON optimized_routes(school_id)",
    ]
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def _get_or_create_school(
    db: Session,
    name: str,
    address: str,
    city: str,
    lat: float,
    lng: float,
    board: str = "CBSE",
    academic_year: str = "2026-27",
    subscription_plan: str = "enterprise",
    subscription_status: str = "active",
) -> School:
    school = db.scalar(select(School).where(School.name == name))
    if school:
        school.address = address
        school.city = city
        school.lat = lat
        school.lng = lng
        school.board = board
        school.academic_year = academic_year
        school.subscription_plan = subscription_plan
        school.subscription_status = subscription_status
        school.active = True
        return school
    school = School(
        name=name,
        address=address,
        city=city,
        board=board,
        academic_year=academic_year,
        subscription_plan=subscription_plan,
        subscription_status=subscription_status,
        active=True,
        logo_url="/assets/logo.png",
        lat=lat,
        lng=lng,
    )
    db.add(school)
    db.flush()
    logger.info("Seeded school %s", name)
    return school


def _get_or_create_user(
    db: Session,
    *,
    school_id: int | None,
    name: str,
    email: str,
    role: UserRole,
    password: str,
    location: str | None = None,
) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user:
        user.name = name
        user.role = role.value
        user.school_id = school_id
        user.location = location
        user.active = True
        return user
    user = User(
        school_id=school_id,
        role=role.value,
        name=name,
        email=email.lower(),
        password_hash=hash_password(password),
        location=location,
        active=True,
    )
    db.add(user)
    db.flush()
    return user


def _get_or_create_class(db: Session, school: School, name: str, teacher_id: int | None = None) -> SchoolClass:
    class_ = db.scalar(select(SchoolClass).where(SchoolClass.school_id == school.id, SchoolClass.name == name))
    if class_:
        if teacher_id and not class_.class_teacher_id:
            class_.class_teacher_id = teacher_id
        return class_
    class_ = SchoolClass(school_id=school.id, name=name, room=f"{name}-01", class_teacher_id=teacher_id)
    db.add(class_)
    db.flush()
    return class_


def _get_or_create_section(db: Session, class_: SchoolClass, name: str) -> Section:
    section = db.scalar(select(Section).where(Section.class_id == class_.id, Section.name == name))
    if section:
        section.school_id = class_.school_id
        return section
    section = Section(school_id=class_.school_id, class_id=class_.id, name=name, capacity=40)
    db.add(section)
    db.flush()
    return section


def _get_or_create_staff_profile(
    db: Session,
    *,
    user: User,
    department: str,
    designation: str,
    employee_code: str,
    salary: float,
) -> StaffProfile:
    profile = db.scalar(select(StaffProfile).where(StaffProfile.employee_code == employee_code))
    if profile:
        profile.department = department
        profile.designation = designation
        profile.base_salary = salary
        profile.active = True
        return profile
    profile = StaffProfile(
        user_id=user.id,
        school_id=user.school_id or 0,
        department=department,
        designation=designation,
        employee_code=employee_code,
        base_salary=salary,
        active=True,
    )
    db.add(profile)
    db.flush()
    return profile


def _upsert_setting(db: Session, school: School, key: str, value: dict) -> None:
    setting = db.scalar(select(AppSetting).where(AppSetting.school_id == school.id, AppSetting.key == key))
    if setting:
        setting.value = value
    else:
        db.add(AppSetting(school_id=school.id, key=key, value=value))


def _seed_students(db: Session, school: School, class_: SchoolClass, sections: list[Section], month: str) -> list[Student]:
    names = [
        "Aanya Sharma",
        "Vihaan Mehta",
        "Anaya Rao",
        "Arjun Singh",
        "Ira Kapoor",
        "Kabir Verma",
        "Myra Iyer",
        "Reyansh Nair",
        "Saanvi Das",
        "Vivaan Joshi",
    ]
    blood_groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    students: list[Student] = []
    for index, base_name in enumerate(names, start=1):
        section = sections[(index - 1) % len(sections)]
        admission_number = f"SCH{school.id}-CLS{class_.name}-{index:02d}"
        email = f"{base_name.replace(' ', '.').lower()}.{school.id}.{class_.name.lower()}@student.bubblebytez.local"
        user = _get_or_create_user(
            db,
            school_id=school.id,
            name=f"{base_name} {class_.name}",
            email=email,
            role=UserRole.STUDENT,
            password="Student@123",
            location=f"{class_.name}-{section.name}",
        )
        student = db.scalar(select(Student).where(Student.admission_number == admission_number))
        lat = (school.lat or 28.6139) + (index * 0.006) + (int(class_.name) * 0.001)
        lng = (school.lng or 77.2090) + (index * 0.005)
        if student:
            student.user_id = user.id
            student.school_id = school.id
            student.section_id = section.id
            student.full_name = user.name
            student.email = email
            student.blood_group = blood_groups[index % len(blood_groups)]
            student.lat = lat
            student.lng = lng
        else:
            student = Student(
                user_id=user.id,
                school_id=school.id,
                section_id=section.id,
                admission_number=admission_number,
                full_name=user.name,
                email=email,
                phone=f"90000{school.id:02d}{int(class_.name):02d}{index:02d}",
                gender="Female" if index % 2 else "Male",
                dob=date(2010, (index % 12) + 1, min(27, index + 1)),
                parent_name=f"Parent {base_name.split()[0]}",
                parent_phone=f"88000{school.id:02d}{int(class_.name):02d}{index:02d}",
                parent_email=f"parent.{base_name.replace(' ', '.').lower()}.{school.id}@bubblebytez.local",
                address=f"Sector {index}, {school.city}",
                blood_group=blood_groups[index % len(blood_groups)],
                lat=lat,
                lng=lng,
                roll_no=index,
                attendance=f"{88 + (index % 10)}%",
                fees_status="Paid" if index % 3 else "Pending",
                academic_status="Active",
                gpa=f"{7.5 + (index % 5) * 0.3:.1f}",
                enrollment_date=date(2025, 4, 1),
                status="Active",
            )
            db.add(student)
        db.flush()
        students.append(student)

        fee = db.scalar(select(StudentFee).where(StudentFee.student_id == student.id, StudentFee.month == month))
        if not fee:
            db.add(
                StudentFee(
                    student_id=student.id,
                    school_id=school.id,
                    month=month,
                    amount=4500 + (int(class_.name) * 100),
                    status="paid" if index % 3 else "pending",
                    payment_mode="online" if index % 2 else "offline",
                )
            )

        if not db.get(StudentLocation, user.id):
            db.add(StudentLocation(user_id=user.id, school_id=school.id, lat=lat, lng=lng))

    return students


def seed_required_records(db: Session) -> None:
    settings = get_settings()
    schools_data = [
        ("DAV Central School", "Connaught Place", "Delhi", 28.6315, 77.2167),
        ("Mumbai Public School", "Bandra West", "Mumbai", 19.0607, 72.8362),
        ("Global International School", "Koramangala", "Bengaluru", 12.9352, 77.6245),
        ("Silicon Valley School", "Salt Lake", "Kolkata", 22.5726, 88.4330),
    ]
    schools = [_get_or_create_school(db, *data) for data in schools_data]
    db.flush()

    super_admin = _get_or_create_user(
        db,
        school_id=None,
        name="System Super Admin",
        email=settings.default_admin_email,
        role=UserRole.SUPER_ADMIN,
        password=settings.default_admin_password,
        location="Global",
    )
    logger.info("Ensured default super admin user %s", super_admin.email)

    month = date.today().strftime("%Y-%m")
    all_students: list[Student] = []
    subjects = ["Mathematics", "Physics", "Chemistry", "English", "Computer Science", "Hindi", "Biology", "History"]

    for school_index, school in enumerate(schools, start=1):
        logger.info("Skipping legacy built-in seed for %s; institute demo data is managed by database/seed/institutes_demo_seed.sql", school.name)
        continue

        seeded_students = db.scalar(
            select(func.count(Student.id)).where(Student.school_id == school.id)
        ) or 0
        seeded_parents = db.scalar(
            select(func.count(User.id)).where(
                User.school_id == school.id,
                User.role == UserRole.PARENT.value,
            )
        ) or 0
        if seeded_students >= 50 and seeded_parents >= 50:
            logger.info("Skipping built-in school seed for %s; demo institute seed already exists", school.name)
            continue

        admin = _get_or_create_user(
            db,
            school_id=school.id,
            name=f"{school.city} Admin",
            email=f"admin.{school.city.lower()}@bubblebytez.local",
            role=UserRole.ADMIN,
            password="Admin@123",
            location=school.city,
        )

        teachers: list[User] = []
        for index in range(1, 17):
            teacher = _get_or_create_user(
                db,
                school_id=school.id,
                name=f"{subjects[(index - 1) % len(subjects)]} Teacher {index} {school.city}",
                email=f"teacher{index}.{school.city.lower()}@bubblebytez.local",
                role=UserRole.TEACHER,
                password="Teacher@123",
                location=subjects[(index - 1) % len(subjects)],
            )
            teachers.append(teacher)
            _get_or_create_staff_profile(
                db,
                user=teacher,
                department="Academics",
                designation="Teacher",
                employee_code=f"S{school_index}-T{index:03d}",
                salary=42000 + (index * 750),
            )

        staff_roles = [
            ("Operations Manager", UserRole.STAFF, "Operations", 38000),
            ("Bus Driver", UserRole.BUS_OPERATOR, "Transport", 30000),
            ("Librarian", UserRole.LIBRARIAN, "Library", 34000),
            ("Accountant", UserRole.ACCOUNTANT, "Finance", 36000),
            ("Receptionist", UserRole.STAFF, "Administration", 26000),
            ("Lab Assistant", UserRole.STAFF, "Laboratory", 28000),
            ("Principal", UserRole.PRINCIPAL, "Management", 52000),
            ("Management Executive", UserRole.MANAGEMENT, "Management", 50000),
            ("HR Manager", UserRole.HR, "Human Resources", 38000),
            ("Transport Manager", UserRole.TRANSPORT_MANAGER, "Transport", 37000),
            ("Security Guard", UserRole.SECURITY_GUARD, "Security", 24000),
        ]
        for index, (designation, role, department, salary) in enumerate(staff_roles, start=1):
            staff_user = _get_or_create_user(
                db,
                school_id=school.id,
                name=f"{designation} {school.city}",
                email=f"{designation.lower().replace(' ', '.')}.{school.city.lower()}@bubblebytez.local",
                role=role,
                password="staff123",
                location=department,
            )
            _get_or_create_staff_profile(
                db,
                user=staff_user,
                department=department,
                designation=designation,
                employee_code=f"S{school_index}-S{index:03d}",
                salary=salary,
            )

        class_students: list[Student] = []
        for class_index, class_name in enumerate(["8", "9", "10", "11", "12"]):
            class_teacher = teachers[class_index % len(teachers)] if teachers else admin
            class_ = _get_or_create_class(db, school, class_name, class_teacher.id)
            sections = [_get_or_create_section(db, class_, "A"), _get_or_create_section(db, class_, "B")]
            class_students.extend(_seed_students(db, school, class_, sections, month))
        all_students.extend(class_students)

        for profile in db.scalars(select(StaffProfile).where(StaffProfile.school_id == school.id)).all():
            if not db.scalar(select(StaffSalary).where(StaffSalary.staff_id == profile.id, StaffSalary.month == month)):
                gross = float(profile.base_salary)
                db.add(
                    StaffSalary(
                        staff_id=profile.id,
                        school_id=school.id,
                        month=month,
                        gross_amount=gross,
                        deductions=round(gross * 0.02, 2),
                        net_amount=round(gross * 0.98, 2),
                        status="generated",
                    )
                )
            if not db.scalar(
                select(StaffAttendance).where(
                    StaffAttendance.staff_id == profile.id,
                    StaffAttendance.attendance_date == date.today(),
                )
            ):
                db.add(
                    StaffAttendance(
                        staff_id=profile.id,
                        school_id=school.id,
                        attendance_date=date.today(),
                        status="present",
                    )
                )

        for index, title in enumerate(["Clean Code", "Mathematics Today", "Indian Geography", "Physics Lab Manual", "English Reader"], start=1):
            if not db.scalar(select(BookInventory).where(BookInventory.school_id == school.id, BookInventory.title == title)):
                db.add(
                    BookInventory(
                        school_id=school.id,
                        isbn=f"BBZ-{school_index}-{index:03d}",
                        title=title,
                        author="Bubblebytez Academic Board",
                        category="Reference",
                        total_copies=12,
                        available_copies=12,
                    )
                )

        if not db.scalar(select(AcademicYear).where(AcademicYear.school_id == school.id, AcademicYear.name == "2026-27")):
            db.add(
                AcademicYear(
                    school_id=school.id,
                    name="2026-27",
                    starts_on=date(2026, 4, 1),
                    ends_on=date(2027, 3, 31),
                    is_active=True,
                )
            )
        _upsert_setting(
            db,
            school,
            "roles_permissions",
            {
                "ADMIN": ["academics:write", "finance:write", "settings:write"],
                "PRINCIPAL": ["monitoring", "academics:review", "staff:review", "finance:read"],
                "MANAGEMENT": ["monitoring", "analytics:read", "finance:read"],
                "TEACHER": ["portal:write", "students:read"],
                "ACCOUNTANT": ["finance:write", "reports:finance"],
                "HR": ["staff:write", "attendance:staff", "performance:write"],
                "LIBRARIAN": ["library:write"],
                "TRANSPORT_MANAGER": ["transport:write", "safety:write"],
                "BUS_OPERATOR": ["transport:write", "staff:self"],
                "SECURITY_GUARD": ["security:write", "visitor:write"],
                "STAFF": ["staff:self"],
                "STUDENT": ["portal:read"],
                "PARENT": ["portal:read"],
            },
        )
        _upsert_setting(db, school, "branding", {"logoUrl": "/assets/logo.png", "primaryColor": "#246BFE"})

        first_section = db.scalar(
            select(Section).join(SchoolClass, SchoolClass.id == Section.class_id).where(SchoolClass.school_id == school.id).order_by(Section.id)
        )
        if first_section:
            if not db.scalar(select(Timetable).where(Timetable.school_id == school.id, Timetable.section_id == first_section.id)):
                for period, subject in enumerate(subjects[:6], start=1):
                    db.add(
                        Timetable(
                            school_id=school.id,
                            section_id=first_section.id,
                            day_of_week="Monday",
                            period=period,
                            subject=subject,
                            teacher_id=teachers[(period - 1) % len(teachers)].id,
                        )
                    )
            if not db.scalar(select(ExamSchedule).where(ExamSchedule.school_id == school.id, ExamSchedule.section_id == first_section.id)):
                db.add(
                    ExamSchedule(
                        school_id=school.id,
                        section_id=first_section.id,
                        subject="Mathematics",
                        exam_date=date.today() + timedelta(days=21),
                        starts_at="09:30",
                    )
                )
            if not db.scalar(select(Homework).where(Homework.school_id == school.id, Homework.section_id == first_section.id)):
                db.add(
                    Homework(
                        school_id=school.id,
                        section_id=first_section.id,
                        teacher_id=teachers[0].id,
                        subject="Mathematics",
                        title="Algebra worksheet",
                        description="Complete exercises 1 to 10.",
                        due_date=date.today() + timedelta(days=3),
                    )
                )
            if not db.scalar(select(Notification).where(Notification.school_id == school.id, Notification.title == "Welcome to Bubblebytez ERP")):
                db.add(
                    Notification(
                        school_id=school.id,
                        audience_role=UserRole.STUDENT.value,
                        title="Welcome to Bubblebytez ERP",
                        body="Your timetable, exams, homework, and alerts are available in the portal.",
                        delivery_status="queued",
                    )
                )

    db.flush()

    teacher = db.scalar(select(User).where(User.role == UserRole.TEACHER.value).order_by(User.id))
    sample_courses = [
        ("Mathematics Foundations", teacher.id if teacher else None),
        ("Physics Lab", teacher.id if teacher else None),
        ("Digital Literacy", None),
    ]
    courses: dict[str, Course] = {}
    for title, teacher_id in sample_courses:
        course = db.scalar(select(Course).where(Course.title == title))
        if not course:
            teacher_school_id = db.get(User, teacher_id).school_id if teacher_id else (schools[0].id if schools else None)
            course = Course(school_id=teacher_school_id, title=title, teacher_id=teacher_id)
            db.add(course)
        elif course.school_id is None:
            course.school_id = db.get(User, teacher_id).school_id if teacher_id else (schools[0].id if schools else None)
        courses[title] = course
    db.flush()

    for index, student in enumerate(all_students[:20]):
        if not student.user_id:
            continue
        for course in courses.values():
            if not db.scalar(select(Enrollment).where(Enrollment.user_id == student.user_id, Enrollment.course_id == course.id)):
                db.add(Enrollment(school_id=student.school_id, user_id=student.user_id, course_id=course.id))
        first_course = courses["Mathematics Foundations"]
        progress = db.scalar(select(Progress).where(Progress.user_id == student.user_id, Progress.course_id == first_course.id))
        if progress:
            progress.school_id = student.school_id
            progress.completion = 70 + (index % 25)
        else:
            db.add(Progress(school_id=student.school_id, user_id=student.user_id, course_id=first_course.id, completion=70 + (index % 25)))

    for school in schools:
        if db.scalar(select(TransportRoute.id).where(TransportRoute.school_id == school.id).limit(1)) is None:
            db.add_all(
                [
                    TransportRoute(school_id=school.id, vehicle="BUS-101", capacity=40, cost=35.0),
                    TransportRoute(school_id=school.id, vehicle="BUS-102", capacity=35, cost=32.0),
                    TransportRoute(school_id=school.id, vehicle="BUS-103", capacity=45, cost=38.0),
                ]
            )
            logger.info("Seeded baseline transport fleet records for %s", school.name)
        if db.scalar(select(Expense.id).where(Expense.school_id == school.id).limit(1)) is None:
            db.add_all(
                [
                    Expense(
                        school_id=school.id,
                        category="Infrastructure",
                        description="Smart classroom maintenance",
                        amount=18500,
                        status="approved",
                        vendor_name="Campus Facilities",
                        invoice_number=f"EXP-{school.id}-001",
                        expense_date=date.today().replace(day=1),
                    ),
                    Expense(
                        school_id=school.id,
                        category="Technology",
                        description="Device support and software renewals",
                        amount=24200,
                        status="approved",
                        vendor_name="IT Operations",
                        invoice_number=f"EXP-{school.id}-002",
                        expense_date=date.today(),
                    ),
                ]
            )
        if db.scalar(select(Asset.id).where(Asset.school_id == school.id).limit(1)) is None:
            db.add_all(
                [
                    Asset(
                        school_id=school.id,
                        asset_tag=f"SCH-{school.id}-LAB-001",
                        name="Computer Lab Workstations",
                        category="computers",
                        location="Computer Lab",
                        purchase_date=date(2025, 6, 1),
                        purchase_cost=420000,
                        current_value=336000,
                        depreciation_rate=0.2,
                        lifecycle_status="active",
                        utilization_percent=82,
                        maintenance_due_on=date.today() + timedelta(days=14),
                    ),
                    Asset(
                        school_id=school.id,
                        asset_tag=f"SCH-{school.id}-BUS-001",
                        name="School Bus Fleet",
                        category="buses",
                        location="Transport Yard",
                        purchase_date=date(2024, 4, 1),
                        purchase_cost=1800000,
                        current_value=1450000,
                        depreciation_rate=0.18,
                        lifecycle_status="active",
                        utilization_percent=71,
                        maintenance_due_on=date.today() - timedelta(days=3),
                    ),
                    Asset(
                        school_id=school.id,
                        asset_tag=f"SCH-{school.id}-SMART-001",
                        name="Smart Boards",
                        category="smart boards",
                        location="Academic Block",
                        purchase_date=date(2025, 1, 15),
                        purchase_cost=260000,
                        current_value=221000,
                        depreciation_rate=0.15,
                        lifecycle_status="active",
                        utilization_percent=88,
                        maintenance_due_on=date.today() + timedelta(days=45),
                    ),
                ]
            )
        if db.scalar(select(Scholarship.id).where(Scholarship.school_id == school.id).limit(1)) is None:
            db.add_all(
                [
                    Scholarship(
                        school_id=school.id,
                        name="Merit Excellence Grant",
                        category="merit",
                        amount=50000,
                        status="approved",
                        academic_year="2026-27",
                    ),
                    Scholarship(
                        school_id=school.id,
                        name="Need Based Aid",
                        category="need_based",
                        amount=75000,
                        status="approved",
                        academic_year="2026-27",
                    ),
                ]
            )

    db.commit()
