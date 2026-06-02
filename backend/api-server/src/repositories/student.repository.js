import { pool } from "../config/db.js";

function toStudent(row) {
  const className = `${row.grade}-${row.section}`;
  return {
    id: row.admission_number,
    name: row.full_name,
    email: row.email || "",
    phone: row.phone || "",
    grade: row.grade,
    section: row.section,
    className,
    rollNo: row.roll_no || 0,
    attendance: row.attendance || "0%",
    fees: row.fees_status || "Pending",
    status: row.academic_status || row.status || "Active",
    gpa: row.gpa || "0.0",
    gender: row.gender || "Male",
    dob: row.dob || "2010-01-01",
    parentName: row.parent_name || "",
    parentPhone: row.parent_phone || "",
    parentEmail: row.parent_email || "",
    address: row.address || "",
    bloodGroup: row.blood_group || "N/A",
    admissionDate: row.enrollment_date || "2024-04-01",
  };
}

export async function getStudents(className) {
  const params = [];
  let where = "";
  if (className) {
    const [grade, section] = className.split("-");
    params.push(grade, section);
    where = "WHERE grade = $1 AND section = $2";
  }

  const result = await pool.query(
    `
      SELECT *
      FROM students
      ${where}
      ORDER BY grade::int NULLS LAST, section, roll_no, full_name
    `,
    params
  );

  return result.rows.map(toStudent);
}

export async function getStudent(id) {
  const result = await pool.query(
    "SELECT * FROM students WHERE admission_number = $1",
    [id]
  );

  return result.rows[0] ? toStudent(result.rows[0]) : null;
}

export async function getClasses() {
  const result = await pool.query(`
    SELECT grade, section, COUNT(*)::int AS total_students
    FROM students
    WHERE grade IS NOT NULL AND section IS NOT NULL
    GROUP BY grade, section
    ORDER BY grade::int NULLS LAST, section
  `);

  return result.rows.map((row) => ({
    name: `${row.grade}-${row.section}`,
    grade: row.grade,
    section: row.section,
    classTeacher: "Class Teacher",
    totalStudents: row.total_students,
    room: `R-${row.grade}${row.section}`,
  }));
}

export async function createStudent(student) {
  const classParts = String(student.className || "").split("-");
  const grade = student.grade || classParts[0];
  const section = student.section || classParts[1];
  const count = await pool.query(
    "SELECT COUNT(*)::int AS count FROM students WHERE grade = $1 AND section = $2",
    [grade, section]
  );
  const rollNo = count.rows[0].count + 1;
  const admissionNumber = `STU-${Date.now().toString().slice(-6)}`;

  const result = await pool.query(
    `
      INSERT INTO students (
        admission_number, full_name, email, phone, grade, section, roll_no,
        attendance, fees_status, academic_status, gpa, gender, dob,
        parent_name, parent_phone, parent_email, address, blood_group, enrollment_date, status
      )
      VALUES ($1,$2,$3,$4,$5,$6,$7,'0%','Pending','Active','0.0',$8,$9,$10,$11,$12,$13,'N/A',CURRENT_DATE,'Active')
      RETURNING *
    `,
    [
      admissionNumber,
      student.name,
      student.email || null,
      student.phone || null,
      grade,
      section,
      rollNo,
      student.gender || null,
      student.dob || null,
      student.parentName || null,
      student.parentPhone || null,
      student.parentEmail || null,
      student.address || null,
    ]
  );

  return toStudent(result.rows[0]);
}
