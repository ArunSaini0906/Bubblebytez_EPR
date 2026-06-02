import * as studentService from "../services/student.service.js";

export async function getAllStudents(req, res, next) {

  try {

    const students = await studentService.listStudents(req.query.className);

    res.json(students);

  } catch (err) {

    next(err);

  }

}

export async function getClasses(req, res, next) {
  try {
    const classes = await studentService.listClasses();
    res.json(classes);
  } catch (err) {
    next(err);
  }
}

export async function getStudent(req, res, next) {
  try {
    const student = await studentService.findStudent(req.params.id);
    if (!student) return res.status(404).json({ error: "Student not found" });
    res.json(student);
  } catch (err) {
    next(err);
  }
}

export async function createStudent(req, res, next) {
  try {
    const student = await studentService.addStudent(req.body);
    res.status(201).json(student);
  } catch (err) {
    next(err);
  }
}
