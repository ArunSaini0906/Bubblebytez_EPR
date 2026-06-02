import express from "express";
import * as controller from "../controllers/student.controller.js";
import { authenticate } from "../middleware/auth.middleware.js";

const router = express.Router();

router.get("/", authenticate, controller.getAllStudents);
router.get("/classes", authenticate, controller.getClasses);
router.get("/:id", authenticate, controller.getStudent);
router.post("/", authenticate, controller.createStudent);

export default router;
