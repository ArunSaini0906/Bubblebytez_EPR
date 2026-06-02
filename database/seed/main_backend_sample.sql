INSERT INTO users(role, name, email, password_hash, location)
VALUES
  ('ADMIN', 'System Admin', 'admin@bubblebytez.local', 'replace_with_bcrypt_hash', 'Campus'),
  ('STUDENT', 'Aanya Sharma', 'aanya.student@bubblebytez.local', 'replace_with_bcrypt_hash', '10-A'),
  ('STUDENT', 'Ethan Brooks', 'ethan.student@bubblebytez.local', 'replace_with_bcrypt_hash', '10-B'),
  ('TEACHER', 'Dr. Sarah Jenkins', 'sarah.teacher@bubblebytez.local', 'replace_with_bcrypt_hash', 'Mathematics'),
  ('STAFF', 'Robert Wilson', 'robert.staff@bubblebytez.local', 'replace_with_bcrypt_hash', 'Operations')
ON CONFLICT (email) DO NOTHING;

INSERT INTO courses(title, teacher_id)
SELECT 'Mathematics Foundations', users.id
FROM users
WHERE users.email = 'sarah.teacher@bubblebytez.local'
ON CONFLICT DO NOTHING;
