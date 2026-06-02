import React, { useState } from "react";
import { motion } from "framer-motion";
import { Search, Filter, Plus, ChevronRight, MoreHorizontal } from "lucide-react";

const students = [
  { id: "STU-2847", name: "Aanya Sharma", grade: "10-A", attendance: "98.2%", fees: "Paid", status: "Active", gpa: "3.8" },
  { id: "STU-2846", name: "Ethan Brooks", grade: "10-B", attendance: "94.5%", fees: "Pending", status: "Active", gpa: "3.5" },
  { id: "STU-2845", name: "Sofia Martinez", grade: "9-A", attendance: "97.1%", fees: "Paid", status: "Active", gpa: "3.9" },
  { id: "STU-2844", name: "James Wilson", grade: "11-A", attendance: "89.3%", fees: "Overdue", status: "Active", gpa: "3.2" },
  { id: "STU-2843", name: "Priya Patel", grade: "12-B", attendance: "96.8%", fees: "Paid", status: "Active", gpa: "3.7" },
  { id: "STU-2842", name: "Lucas Anderson", grade: "8-A", attendance: "92.4%", fees: "Paid", status: "Active", gpa: "3.4" },
  { id: "STU-2841", name: "Emma Thompson", grade: "10-A", attendance: "99.1%", fees: "Paid", status: "Active", gpa: "4.0" },
  { id: "STU-2840", name: "Ravi Kumar", grade: "11-B", attendance: "85.6%", fees: "Pending", status: "Warning", gpa: "2.9" },
  { id: "STU-2839", name: "Olivia Davis", grade: "9-B", attendance: "95.7%", fees: "Paid", status: "Active", gpa: "3.6" },
  { id: "STU-2838", name: "Noah Kim", grade: "12-A", attendance: "97.9%", fees: "Paid", status: "Active", gpa: "3.8" },
];

const feeColors: Record<string, string> = {
  Paid: "bg-success/10 text-success",
  Pending: "bg-warning/10 text-warning",
  Overdue: "bg-destructive/10 text-destructive",
};

const statusColors: Record<string, string> = {
  Active: "bg-success/10 text-success",
  Warning: "bg-warning/10 text-warning",
  Inactive: "bg-muted text-muted-foreground",
};

export default function Students() {
  const [search, setSearch] = useState("");
  const filtered = students.filter(
    (s) =>
      s.name.toLowerCase().includes(search.toLowerCase()) ||
      s.id.toLowerCase().includes(search.toLowerCase()) ||
      s.grade.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Students</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Manage and view all enrolled students
          </p>
        </div>
        <button className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2.5 rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors">
          <Plus className="w-4 h-4" />
          Add Student
        </button>
      </div>

      {/* Filters */}
      <div className="flex gap-3">
        <div className="flex items-center bg-card rounded-lg px-3 py-2 flex-1 max-w-md shadow-card focus-within:ring-2 focus-within:ring-primary/20 transition-shadow">
          <Search className="w-4 h-4 text-muted-foreground" />
          <input
            type="text"
            placeholder="Search by name, ID, or grade..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="bg-transparent border-none outline-none text-sm ml-2 w-full placeholder:text-muted-foreground/60"
          />
        </div>
        <button className="flex items-center gap-2 bg-card px-4 py-2 rounded-lg text-sm text-muted-foreground hover:text-foreground shadow-card hover:shadow-card-hover transition-all">
          <Filter className="w-4 h-4" />
          Filters
        </button>
      </div>

      {/* Table */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="bg-card rounded-xl shadow-card overflow-hidden"
      >
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="shadow-border-bottom">
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Student ID</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Name</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Grade</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">GPA</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Attendance</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Fees</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Status</th>
                <th className="px-6 py-3"></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((student, i) => (
                <tr
                  key={student.id}
                  className="shadow-border-bottom hover:bg-surface-hover transition-colors cursor-pointer"
                >
                  <td className="px-6 py-4 text-sm font-mono text-muted-foreground tabular-nums">{student.id}</td>
                  <td className="px-6 py-4 text-sm font-medium text-foreground">{student.name}</td>
                  <td className="px-6 py-4 text-sm text-foreground">{student.grade}</td>
                  <td className="px-6 py-4 text-sm font-mono tabular-nums text-foreground">{student.gpa}</td>
                  <td className="px-6 py-4 text-sm font-mono tabular-nums text-foreground">{student.attendance}</td>
                  <td className="px-6 py-4">
                    <span className={`text-xs font-medium px-2 py-1 rounded-full ${feeColors[student.fees]}`}>
                      {student.fees}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <span className={`text-xs font-medium px-2 py-1 rounded-full ${statusColors[student.status]}`}>
                      {student.status}
                    </span>
                  </td>
                  <td className="px-6 py-4">
                    <button className="p-1 text-muted-foreground hover:text-foreground rounded transition-colors">
                      <MoreHorizontal className="w-4 h-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center justify-between px-6 py-4 shadow-border-bottom" style={{ boxShadow: "0 -1px 0 rgba(0,0,0,0.04)" }}>
          <span className="text-sm text-muted-foreground">
            Showing {filtered.length} of {students.length} students
          </span>
          <div className="flex gap-2">
            <button className="px-3 py-1.5 text-sm text-muted-foreground bg-background rounded-md hover:bg-surface-hover transition-colors">Previous</button>
            <button className="px-3 py-1.5 text-sm text-primary-foreground bg-primary rounded-md hover:bg-primary/90 transition-colors">1</button>
            <button className="px-3 py-1.5 text-sm text-muted-foreground bg-background rounded-md hover:bg-surface-hover transition-colors">Next</button>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
