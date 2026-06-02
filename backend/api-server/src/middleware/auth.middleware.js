import jwt from "jsonwebtoken";
import { env } from "../config/env.js";

export function authenticate(req, res, next) {

  const auth = req.headers.authorization;

  if (!auth) return res.status(401).json({ error: "Unauthorized" });

  const token = auth.split(" ")[1];

  try {

    const decoded = jwt.verify(token, env.JWT_SECRET);

    req.user = decoded;

    next();

  } catch {

    res.status(401).json({ error: "Invalid token" });

  }

}