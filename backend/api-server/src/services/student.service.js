import { createStudent, getClasses, getStudent, getStudents } from "../repositories/student.repository.js";

export async function listStudents(className) {

  const students = await getStudents(className);

  return students;

}

export async function listClasses() {
  return getClasses();
}

export async function findStudent(id) {
  return getStudent(id);
}

export async function addStudent(student) {
  return createStudent(student);
}
