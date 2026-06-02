import bcrypt from "bcrypt";
import jwt from "jsonwebtoken";
import { env } from "../config/env.js";
import { createUser, findUserByEmail } from "../repositories/user.repository.js";

function publicUser(user) {
  return {
    id: String(user.id),
    name: user.name,
    email: user.email,
    role: user.role || "STUDENT",
    tenant_id: "demo-school",
  };
}

export async function register(name, email, password, role) {

  const hash = await bcrypt.hash(password, 10);

  await createUser(name, email, hash, role);

  const user = await findUserByEmail(email);

  return publicUser(user);
}

export async function login(email, password) {

  const user = await findUserByEmail(email);

  if (!user) throw new Error("User not found");

  const valid = await bcrypt.compare(password, user.password_hash);

  if (!valid) throw new Error("Invalid credentials");

  const token = jwt.sign({ id: user.id, role: user.role }, env.JWT_SECRET, {
    expiresIn: "1h"
  });

  return { token, user: publicUser(user) };
}
