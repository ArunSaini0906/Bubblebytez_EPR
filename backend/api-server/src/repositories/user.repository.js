import { pool } from "../config/db.js";

export async function findUserByEmail(email) {

  const result = await pool.query(
    `SELECT users.*, roles.name AS role
     FROM users
     LEFT JOIN roles ON roles.id = users.role_id
     WHERE users.email=$1`,
    [email]
  );

  return result.rows[0];
}

export async function createUser(name, email, password_hash, role = "STUDENT") {

  const result = await pool.query(
    `INSERT INTO users(name,email,password_hash,role_id)
     SELECT $1,$2,$3,roles.id FROM roles WHERE roles.name=$4
     RETURNING *`,
    [name, email, password_hash, role.toUpperCase()]
  );

  return result.rows[0];
}
