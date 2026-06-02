import express from "express";
import cors from "cors";

import authRoutes from "./routes/auth.routes.js";
import studentRoutes from "./routes/student.routes.js";
import { errorHandler } from "./middleware/error.middleware.js";
import { env } from "./config/env.js";
import { initDb } from "./config/initDb.js";
import { pool } from "./config/db.js";

const app = express();

app.use(cors({ origin: process.env.CORS_ORIGIN || true }));
app.use(express.json());

app.get("/", (req, res) => {
  res.json({
    message: "Education ERP API running"
  });
});

app.get("/api/health", async (req, res, next) => {
  try {
    const result = await pool.query("SELECT NOW() AS database_time");
    res.json({
      status: "ok",
      database: "connected",
      databaseTime: result.rows[0].database_time,
    });
  } catch (error) {
    next(error);
  }
});

app.use("/api/auth", authRoutes);
app.use("/api/students", studentRoutes);
app.use(errorHandler);

async function initDbWithRetry(attempts = 15) {
  for (let attempt = 1; attempt <= attempts; attempt += 1) {
    try {
      await initDb();
      return;
    } catch (error) {
      if (attempt === attempts) throw error;
      console.log(`Database not ready, retrying (${attempt}/${attempts})...`);
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
  }
}

initDbWithRetry()
  .then(() => {
    app.listen(env.PORT, () => {
      console.log(`API running on port ${env.PORT}`);
    });
  })
  .catch((error) => {
    console.error("Failed to initialize database", error);
    process.exit(1);
  });
