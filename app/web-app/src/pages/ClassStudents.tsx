import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, Search, Plus, ChevronRight, AlertCircle, Loader2 } from "lucide-react";
import type { ClassInfo, StudentRecord } from "@/data/schoolData";
import { useAuthStore } from "@/store/authStore";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { fetchClasses, fetchStudents } from "@/lib/api";

const feeColors: Record<string, string> = {
  Paid: "bg-success/10 text-success",
  Pending: "bg-warning/10 text-warning",
  Overdue: "bg-destructive/10 text-destructive",
};

const statusColors: Record<string, string> = {
  Active: "bg-success/10 text-success",
  Warning: "bg-warning/10 text-warning",
  Inactive: "bg-muted text-muted-foreground",
  "On Leave": "bg-warning/10 text-warning",
};

export default function ClassStudents() {
  const { className } = useParams<{ className: string }>();
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const basePath = user?.role === "ADMIN" ? "/admin" : "/teacher";
  const [search, setSearch] = useState("");
  const [classes, setClasses] = useState<ClassInfo[]>([]);
  const [students, setStudents] = useState<StudentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const classInfo = classes.find((c) => c.name === className);

  useEffect(() => {
    fetchClasses().then(setClasses).catch((err) => console.error("[Bubblebytez Admin] Class metadata fetch failed", err));
  }, []);

  useEffect(() => {
    setStudents([]);
    setLoading(true);
    setError("");
    fetchStudents(className)
      .then((rows) => {
        console.info("[Bubblebytez Admin] Loaded students", { className, count: rows.length });
        setStudents(rows);
      })
      .catch((err) => {
        const message = err instanceof Error ? err.message : "Unable to load students";
        console.error("[Bubblebytez Admin] Student fetch failed", err);
        setError(message);
        setStudents([]);
      })
      .finally(() => setLoading(false));
  }, [className]);

  const filtered = students.filter(
    (s) =>
      s.name.toLowerCase().includes(search.toLowerCase()) ||
      s.id.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={() => navigate(`${basePath}/students`)}>
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-foreground">Class {className}</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              {classInfo ? `${classInfo.classTeacher} · Room ${classInfo.room}` : ""}
              {" · "}{students.length} students
            </p>
          </div>
        </div>
        {user?.role === "ADMIN" && (
          <Button onClick={() => navigate(`${basePath}/students/new`)}>
            <Plus className="w-4 h-4 mr-2" /> Add Student
          </Button>
        )}
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      )}

      {/* Search */}
      <div className="flex items-center bg-card rounded-lg px-3 py-2 max-w-md shadow-card focus-within:ring-2 focus-within:ring-primary/20 transition-shadow">
        <Search className="w-4 h-4 text-muted-foreground" />
        <input
          type="text"
          placeholder="Search students..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-transparent border-none outline-none text-sm ml-2 w-full placeholder:text-muted-foreground/60 text-foreground"
        />
      </div>

      {/* Students table */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-card rounded-xl shadow-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="shadow-border-bottom">
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Roll</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Student ID</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Name</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">GPA</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Attendance</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Fees</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Status</th>
                <th className="px-6 py-3"></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((s) => (
                <tr
                  key={s.id}
                  className="shadow-border-bottom hover:bg-surface-hover transition-colors cursor-pointer"
                  onClick={() => navigate(`${basePath}/students/detail/${s.id}`)}
                >
                  <td className="px-6 py-4 text-sm tabular-nums text-muted-foreground">{s.rollNo}</td>
                  <td className="px-6 py-4 text-sm font-mono text-muted-foreground">{s.id}</td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                        <span className="text-xs font-semibold text-primary">{s.name[0]}</span>
                      </div>
                      <span className="text-sm font-medium text-foreground">{s.name}</span>
                    </div>
                  </td>
                  <td className="px-6 py-4 text-sm font-mono tabular-nums text-foreground">{s.gpa}</td>
                  <td className="px-6 py-4 text-sm font-mono tabular-nums text-foreground">{s.attendance}</td>
                  <td className="px-6 py-4">
                    <span className={`text-xs font-medium px-2 py-1 rounded-full ${feeColors[s.fees]}`}>{s.fees}</span>
                  </td>
                  <td className="px-6 py-4">
                    <span className={`text-xs font-medium px-2 py-1 rounded-full ${statusColors[s.status]}`}>{s.status}</span>
                  </td>
                  <td className="px-6 py-4">
                    <ChevronRight className="w-4 h-4 text-muted-foreground" />
                  </td>
                </tr>
              ))}
              {loading && (
                <tr>
                  <td colSpan={8} className="text-center py-12 text-muted-foreground text-sm">
                    <Loader2 className="mx-auto mb-3 h-5 w-5 animate-spin" />
                    Loading students...
                  </td>
                </tr>
              )}
              {!loading && filtered.length === 0 && (
                <tr><td colSpan={8} className="text-center py-12 text-muted-foreground text-sm">No students found. Add a student to this class to see it here.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </motion.div>
    </div>
  );
}
