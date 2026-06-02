import pkg from "pg";
import { env } from "./env.js";

const { Pool } = pkg;

export const pool = new Pool(
  env.DB_URL
    ? { connectionString: env.DB_URL }
    : {
        host: process.env.PGHOST || "localhost",
        port: Number(process.env.PGPORT || 5432),
        user: process.env.PGUSER || "bubblebytez",
        password: process.env.PGPASSWORD || "bubblebytez",
        database: process.env.PGDATABASE || "bubblebytez",
      }
);
