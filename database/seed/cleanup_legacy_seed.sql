BEGIN;

CREATE TEMP TABLE legacy_user_ids AS
SELECT id
FROM users
WHERE email LIKE '%@student.bubblebytez.local'
   OR email ~ '^teacher([3-9]|1[0-9])\.(delhi|mumbai|bengaluru|kolkata)@bubblebytez\.local$'
   OR email ~ '^(operations\.manager|bus\.driver|librarian|lab\.assistant|management\.executive|hr\.manager|transport\.manager|security\.guard)\.(delhi|mumbai|bengaluru|kolkata)@bubblebytez\.local$';

CREATE TEMP TABLE legacy_staff_ids AS
SELECT id
FROM staff_profiles
WHERE user_id IN (SELECT id FROM legacy_user_ids);

CREATE TEMP TABLE legacy_student_ids AS
SELECT id
FROM students
WHERE user_id IN (SELECT id FROM legacy_user_ids);

UPDATE classes
SET class_teacher_id = NULL
WHERE class_teacher_id IN (SELECT id FROM legacy_user_ids);

UPDATE timetables
SET teacher_id = NULL
WHERE teacher_id IN (SELECT id FROM legacy_user_ids);

UPDATE courses
SET teacher_id = NULL
WHERE teacher_id IN (SELECT id FROM legacy_user_ids);

DELETE FROM staff_salary
WHERE staff_id IN (SELECT id FROM legacy_staff_ids);

DELETE FROM staff_attendance
WHERE staff_id IN (SELECT id FROM legacy_staff_ids);

DELETE FROM leave_requests
WHERE staff_id IN (SELECT id FROM legacy_staff_ids);

DELETE FROM staff_tasks
WHERE staff_id IN (SELECT id FROM legacy_staff_ids);

DELETE FROM staff_profiles
WHERE id IN (SELECT id FROM legacy_staff_ids);

DELETE FROM student_fees
WHERE student_id IN (SELECT id FROM legacy_student_ids);

DELETE FROM student_locations
WHERE user_id IN (SELECT id FROM legacy_user_ids);

DELETE FROM progress
WHERE user_id IN (SELECT id FROM legacy_user_ids);

DELETE FROM enrollments
WHERE user_id IN (SELECT id FROM legacy_user_ids);

DELETE FROM students
WHERE id IN (SELECT id FROM legacy_student_ids);

DELETE FROM audit_logs
WHERE user_id IN (SELECT id FROM legacy_user_ids);

DELETE FROM users
WHERE id IN (SELECT id FROM legacy_user_ids);

COMMIT;
