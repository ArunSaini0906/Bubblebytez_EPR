// Shared mock data for class-wise student browsing

export interface StudentRecord {
  id: string | number;
  studentId?: string;
  sectionId?: number;
  classId?: number;
  schoolId?: number;
  name: string;
  grade: string;
  section: string;
  className: string;
  rollNo: number;
  attendance: string;
  fees: "Paid" | "Pending" | "Overdue";
  status: "Active" | "Warning" | "Inactive" | "On Leave";
  gpa: string;
  gender: "Male" | "Female";
  dob: string;
  parentName: string;
  parentPhone: string;
  parentEmail: string;
  address: string;
  bloodGroup: string;
  admissionDate: string;
}

export interface ClassInfo {
  id?: number;
  schoolId?: number;
  name: string;
  grade: string;
  section: string;
  classTeacher: string;
  totalStudents: number;
  room: string;
}

export const classes: ClassInfo[] = [
  { name: "8-A", grade: "8", section: "A", classTeacher: "Ms. Emily Ross", totalStudents: 36, room: "R-101" },
  { name: "8-B", grade: "8", section: "B", classTeacher: "Mr. Robert Taylor", totalStudents: 34, room: "R-102" },
  { name: "9-A", grade: "9", section: "A", classTeacher: "Mrs. Lakshmi Rao", totalStudents: 38, room: "R-201" },
  { name: "9-B", grade: "9", section: "B", classTeacher: "Mr. David Park", totalStudents: 35, room: "R-202" },
  { name: "10-A", grade: "10", section: "A", classTeacher: "Dr. Sarah Jenkins", totalStudents: 32, room: "R-301" },
  { name: "10-B", grade: "10", section: "B", classTeacher: "Prof. Michael Chen", totalStudents: 30, room: "R-302" },
  { name: "11-A", grade: "11", section: "A", classTeacher: "Mr. David Park", totalStudents: 28, room: "R-305" },
  { name: "11-B", grade: "11", section: "B", classTeacher: "Mrs. Lakshmi Rao", totalStudents: 26, room: "R-306" },
  { name: "12-A", grade: "12", section: "A", classTeacher: "Prof. Michael Chen", totalStudents: 24, room: "R-401" },
  { name: "12-B", grade: "12", section: "B", classTeacher: "Dr. Sarah Jenkins", totalStudents: 22, room: "R-402" },
];

export const allStudents: StudentRecord[] = [
  { id: "STU-2847", name: "Aanya Sharma", grade: "10", section: "A", className: "10-A", rollNo: 1, attendance: "98.2%", fees: "Paid", status: "Active", gpa: "3.8", gender: "Female", dob: "2010-03-15", parentName: "Rajesh Sharma", parentPhone: "+91 98765 43210", parentEmail: "rajesh.sharma@email.com", address: "12 Maple Street, Delhi", bloodGroup: "B+", admissionDate: "2022-04-01" },
  { id: "STU-2846", name: "Ethan Brooks", grade: "10", section: "B", className: "10-B", rollNo: 2, attendance: "94.5%", fees: "Pending", status: "Active", gpa: "3.5", gender: "Male", dob: "2010-07-22", parentName: "Mark Brooks", parentPhone: "+1 555-0101", parentEmail: "mark.brooks@email.com", address: "45 Oak Avenue", bloodGroup: "O+", admissionDate: "2022-04-01" },
  { id: "STU-2845", name: "Sofia Martinez", grade: "9", section: "A", className: "9-A", rollNo: 1, attendance: "97.1%", fees: "Paid", status: "Active", gpa: "3.9", gender: "Female", dob: "2011-01-10", parentName: "Carlos Martinez", parentPhone: "+1 555-0102", parentEmail: "carlos.m@email.com", address: "78 Pine Road", bloodGroup: "A+", admissionDate: "2023-04-01" },
  { id: "STU-2844", name: "James Wilson", grade: "11", section: "A", className: "11-A", rollNo: 1, attendance: "89.3%", fees: "Overdue", status: "Active", gpa: "3.2", gender: "Male", dob: "2009-11-05", parentName: "Thomas Wilson", parentPhone: "+1 555-0103", parentEmail: "thomas.w@email.com", address: "23 Elm Street", bloodGroup: "AB+", admissionDate: "2021-04-01" },
  { id: "STU-2843", name: "Priya Patel", grade: "12", section: "B", className: "12-B", rollNo: 1, attendance: "96.8%", fees: "Paid", status: "Active", gpa: "3.7", gender: "Female", dob: "2008-06-18", parentName: "Amit Patel", parentPhone: "+91 98765 43211", parentEmail: "amit.patel@email.com", address: "56 Gandhi Nagar, Mumbai", bloodGroup: "O-", admissionDate: "2020-04-01" },
  { id: "STU-2842", name: "Lucas Anderson", grade: "8", section: "A", className: "8-A", rollNo: 1, attendance: "92.4%", fees: "Paid", status: "Active", gpa: "3.4", gender: "Male", dob: "2012-09-30", parentName: "John Anderson", parentPhone: "+1 555-0104", parentEmail: "john.a@email.com", address: "90 Birch Lane", bloodGroup: "B-", admissionDate: "2024-04-01" },
  { id: "STU-2841", name: "Emma Thompson", grade: "10", section: "A", className: "10-A", rollNo: 3, attendance: "99.1%", fees: "Paid", status: "Active", gpa: "4.0", gender: "Female", dob: "2010-12-01", parentName: "David Thompson", parentPhone: "+1 555-0105", parentEmail: "david.t@email.com", address: "34 Willow Drive", bloodGroup: "A-", admissionDate: "2022-04-01" },
  { id: "STU-2840", name: "Ravi Kumar", grade: "11", section: "B", className: "11-B", rollNo: 1, attendance: "85.6%", fees: "Pending", status: "Warning", gpa: "2.9", gender: "Male", dob: "2009-04-14", parentName: "Suresh Kumar", parentPhone: "+91 98765 43212", parentEmail: "suresh.k@email.com", address: "67 Nehru Road, Bangalore", bloodGroup: "O+", admissionDate: "2021-04-01" },
  { id: "STU-2839", name: "Olivia Davis", grade: "9", section: "B", className: "9-B", rollNo: 1, attendance: "95.7%", fees: "Paid", status: "Active", gpa: "3.6", gender: "Female", dob: "2011-08-25", parentName: "Michael Davis", parentPhone: "+1 555-0106", parentEmail: "michael.d@email.com", address: "12 Cedar Court", bloodGroup: "AB-", admissionDate: "2023-04-01" },
  { id: "STU-2838", name: "Noah Kim", grade: "12", section: "A", className: "12-A", rollNo: 1, attendance: "97.9%", fees: "Paid", status: "Active", gpa: "3.8", gender: "Male", dob: "2008-02-28", parentName: "Jin Kim", parentPhone: "+1 555-0107", parentEmail: "jin.kim@email.com", address: "89 Spruce Way", bloodGroup: "A+", admissionDate: "2020-04-01" },
  { id: "STU-2837", name: "Isha Gupta", grade: "10", section: "A", className: "10-A", rollNo: 4, attendance: "96.5%", fees: "Paid", status: "Active", gpa: "3.6", gender: "Female", dob: "2010-05-20", parentName: "Vikram Gupta", parentPhone: "+91 98765 43213", parentEmail: "vikram.g@email.com", address: "45 MG Road, Delhi", bloodGroup: "B+", admissionDate: "2022-04-01" },
  { id: "STU-2836", name: "Liam Johnson", grade: "10", section: "B", className: "10-B", rollNo: 3, attendance: "91.2%", fees: "Overdue", status: "Active", gpa: "3.1", gender: "Male", dob: "2010-10-08", parentName: "Peter Johnson", parentPhone: "+1 555-0108", parentEmail: "peter.j@email.com", address: "67 Ash Street", bloodGroup: "O+", admissionDate: "2022-04-01" },
  { id: "STU-2835", name: "Meera Reddy", grade: "8", section: "B", className: "8-B", rollNo: 1, attendance: "93.8%", fees: "Paid", status: "Active", gpa: "3.5", gender: "Female", dob: "2012-07-12", parentName: "Kiran Reddy", parentPhone: "+91 98765 43214", parentEmail: "kiran.r@email.com", address: "23 Jubilee Hills, Hyderabad", bloodGroup: "A+", admissionDate: "2024-04-01" },
  { id: "STU-2834", name: "Daniel Lee", grade: "11", section: "A", className: "11-A", rollNo: 2, attendance: "94.1%", fees: "Paid", status: "Active", gpa: "3.4", gender: "Male", dob: "2009-03-03", parentName: "Kevin Lee", parentPhone: "+1 555-0109", parentEmail: "kevin.l@email.com", address: "101 Maple Court", bloodGroup: "AB+", admissionDate: "2021-04-01" },
  { id: "STU-2833", name: "Zara Khan", grade: "9", section: "A", className: "9-A", rollNo: 2, attendance: "97.3%", fees: "Pending", status: "Active", gpa: "3.7", gender: "Female", dob: "2011-11-19", parentName: "Irfan Khan", parentPhone: "+91 98765 43215", parentEmail: "irfan.k@email.com", address: "78 Banjara Hills, Hyderabad", bloodGroup: "B-", admissionDate: "2023-04-01" },
  { id: "STU-2832", name: "Alex Turner", grade: "8", section: "A", className: "8-A", rollNo: 2, attendance: "90.5%", fees: "Paid", status: "Active", gpa: "3.3", gender: "Male", dob: "2012-04-17", parentName: "Steve Turner", parentPhone: "+1 555-0110", parentEmail: "steve.t@email.com", address: "55 Cypress Lane", bloodGroup: "O-", admissionDate: "2024-04-01" },
];

export function getStudentsByClass(className: string): StudentRecord[] {
  return allStudents.filter((s) => s.className === className);
}

export function getStudentById(id: string): StudentRecord | undefined {
  return allStudents.find((s) => s.id === id);
}
