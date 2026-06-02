import bcrypt from "bcrypt";
import { pool } from "./db.js";

const demoStudents = [
  ["STU-2847", "Aanya Sharma", "aanya.student@example.com", "+91 98765 43210", "10", "A", 1, "98.2%", "Paid", "Active", "3.8", "Female", "2010-03-15", "Rajesh Sharma", "+91 98765 43210", "rajesh.sharma@email.com", "12 Maple Street, Delhi", "B+", "2022-04-01"],
  ["STU-2846", "Ethan Brooks", "ethan.student@example.com", "+1 555-0101", "10", "B", 2, "94.5%", "Pending", "Active", "3.5", "Male", "2010-07-22", "Mark Brooks", "+1 555-0101", "mark.brooks@email.com", "45 Oak Avenue", "O+", "2022-04-01"],
  ["STU-2845", "Sofia Martinez", "sofia.student@example.com", "+1 555-0102", "9", "A", 1, "97.1%", "Paid", "Active", "3.9", "Female", "2011-01-10", "Carlos Martinez", "+1 555-0102", "carlos.m@email.com", "78 Pine Road", "A+", "2023-04-01"],
  ["STU-2844", "James Wilson", "james.student@example.com", "+1 555-0103", "11", "A", 1, "89.3%", "Overdue", "Active", "3.2", "Male", "2009-11-05", "Thomas Wilson", "+1 555-0103", "thomas.w@email.com", "23 Elm Street", "AB+", "2021-04-01"],
  ["STU-2843", "Priya Patel", "priya.student@example.com", "+91 98765 43211", "12", "B", 1, "96.8%", "Paid", "Active", "3.7", "Female", "2008-06-18", "Amit Patel", "+91 98765 43211", "amit.patel@email.com", "56 Gandhi Nagar, Mumbai", "O-", "2020-04-01"],
  ["STU-2842", "Lucas Anderson", "lucas.student@example.com", "+1 555-0104", "8", "A", 1, "92.4%", "Paid", "Active", "3.4", "Male", "2012-09-30", "John Anderson", "+1 555-0104", "john.a@email.com", "90 Birch Lane", "B-", "2024-04-01"],
];

export async function initDb() {
  await pool.query(`
    CREATE TABLE IF NOT EXISTS roles (
      id SERIAL PRIMARY KEY,
      name VARCHAR(50) UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS users (
      id SERIAL PRIMARY KEY,
      name VARCHAR(100) NOT NULL,
      email VARCHAR(150) UNIQUE NOT NULL,
      password_hash TEXT NOT NULL,
      role_id INTEGER REFERENCES roles(id),
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS students (
      id SERIAL PRIMARY KEY,
      user_id INTEGER REFERENCES users(id),
      admission_number VARCHAR(50) UNIQUE,
      enrollment_date DATE,
      status VARCHAR(20)
    );

    ALTER TABLE students ADD COLUMN IF NOT EXISTS full_name VARCHAR(120);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS email VARCHAR(150);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS phone VARCHAR(40);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS grade VARCHAR(20);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS section VARCHAR(10);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS roll_no INTEGER;
    ALTER TABLE students ADD COLUMN IF NOT EXISTS attendance VARCHAR(20) DEFAULT '0%';
    ALTER TABLE students ADD COLUMN IF NOT EXISTS fees_status VARCHAR(20) DEFAULT 'Pending';
    ALTER TABLE students ADD COLUMN IF NOT EXISTS academic_status VARCHAR(20) DEFAULT 'Active';
    ALTER TABLE students ADD COLUMN IF NOT EXISTS gpa VARCHAR(10) DEFAULT '0.0';
    ALTER TABLE students ADD COLUMN IF NOT EXISTS gender VARCHAR(20);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS dob DATE;
    ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_name VARCHAR(120);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_phone VARCHAR(40);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS parent_email VARCHAR(150);
    ALTER TABLE students ADD COLUMN IF NOT EXISTS address TEXT;
    ALTER TABLE students ADD COLUMN IF NOT EXISTS blood_group VARCHAR(10);
  `);

  await pool.query(`
    INSERT INTO roles (name)
    VALUES ('ADMIN'), ('TEACHER'), ('STUDENT'), ('STAFF'), ('PARENT')
    ON CONFLICT (name) DO NOTHING
  `);

  const adminPassword = await bcrypt.hash("Platform@123", 10);
  await pool.query(
    `
      INSERT INTO users (name, email, password_hash, role_id)
      SELECT $1, $2, $3, roles.id
      FROM roles
      WHERE roles.name = 'ADMIN'
      ON CONFLICT (email) DO UPDATE
      SET name = EXCLUDED.name,
          password_hash = EXCLUDED.password_hash,
          role_id = EXCLUDED.role_id
    `,
    ["Admin User", "admin@bubblebytez.local", adminPassword]
  );

  for (const student of demoStudents) {
    await pool.query(
      `
        INSERT INTO students (
          admission_number, full_name, email, phone, grade, section, roll_no,
          attendance, fees_status, academic_status, gpa, gender, dob,
          parent_name, parent_phone, parent_email, address, blood_group, enrollment_date, status
        )
        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,'Active')
        ON CONFLICT (admission_number) DO NOTHING
      `,
      student
    );
  }
}
