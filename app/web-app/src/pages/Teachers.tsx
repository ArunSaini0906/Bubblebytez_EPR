import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Plus, Mail, Phone, AlertCircle, Loader2 } from "lucide-react";
import { fetchUsers } from "@/lib/api";
import type { User } from "@/store/authStore";

const statusClass = "bg-success/10 text-success";

export default function Teachers() {
  const [teachers, setTeachers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    fetchUsers("TEACHER")
      .then((rows) => {
        console.info("[Bubblebytez Admin] Loaded teachers", rows.length);
        setTeachers(rows);
      })
      .catch((err) => {
        const message = err instanceof Error ? err.message : "Unable to load teachers";
        console.error("[Bubblebytez Admin] Teacher fetch failed", err);
        setError(message);
        setTeachers([]);
      })
      .finally(() => setLoading(false));
  }, []);

  const subjectCount = new Set(teachers.map((teacher) => teacher.location || "General")).size;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Teachers</h1>
          <p className="text-sm text-muted-foreground mt-1">Faculty accounts loaded from PostgreSQL</p>
        </div>
        <button onClick={() => window.location.href = "/admin/teachers/new"} className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2.5 rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors">
          <Plus className="w-4 h-4" />
          Add Teacher
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { label: "Total Faculty", value: teachers.length.toString(), sub: "teacher accounts" },
          { label: "Active", value: teachers.length.toString(), sub: "ready to sign in" },
          { label: "Subjects", value: subjectCount.toString(), sub: "assigned areas" },
        ].map((stat, i) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.4 }}
            className="bg-card p-5 rounded-xl shadow-card"
          >
            <span className="text-sm text-muted-foreground">{stat.label}</span>
            <p className="text-2xl font-semibold tracking-tight tabular-nums text-foreground mt-1">{stat.value}</p>
            <span className="text-xs text-muted-foreground/70">{stat.sub}</span>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {loading && (
          <div className="bg-card rounded-xl shadow-card p-10 text-center text-sm text-muted-foreground md:col-span-2 lg:col-span-3">
            <Loader2 className="mx-auto mb-3 h-5 w-5 animate-spin" />
            Loading teachers...
          </div>
        )}

        {!loading && teachers.map((teacher, i) => (
          <motion.div
            key={teacher.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.4 }}
            className="bg-card rounded-xl shadow-card hover:shadow-card-hover transition-shadow p-5 cursor-pointer group"
          >
            <div className="flex items-start justify-between mb-4">
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                  <span className="text-sm font-semibold text-primary">
                    {teacher.name.split(" ").map((part) => part[0]).join("").slice(0, 2)}
                  </span>
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-medium text-foreground truncate">{teacher.name}</p>
                  <p className="text-xs text-muted-foreground truncate">{teacher.location || "General Faculty"}</p>
                </div>
              </div>
              <span className={`text-xs font-medium px-2 py-1 rounded-full ${statusClass}`}>
                Active
              </span>
            </div>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between gap-3">
                <span className="text-muted-foreground">Teacher ID</span>
                <span className="text-foreground font-mono text-xs">TCH-{teacher.id}</span>
              </div>
              <div className="flex justify-between gap-3">
                <span className="text-muted-foreground">Email</span>
                <span className="text-foreground text-xs truncate">{teacher.email}</span>
              </div>
              <div className="flex justify-between gap-3">
                <span className="text-muted-foreground">Role</span>
                <span className="text-foreground tabular-nums">{teacher.role}</span>
              </div>
            </div>
            <div className="flex gap-2 mt-4 pt-4" style={{ boxShadow: "0 -1px 0 rgba(0,0,0,0.04)" }}>
              <button className="flex-1 flex items-center justify-center gap-1.5 py-2 text-xs text-muted-foreground hover:text-primary hover:bg-surface-active rounded-lg transition-colors">
                <Mail className="w-3.5 h-3.5" /> Email
              </button>
              <button className="flex-1 flex items-center justify-center gap-1.5 py-2 text-xs text-muted-foreground hover:text-primary hover:bg-surface-active rounded-lg transition-colors">
                <Phone className="w-3.5 h-3.5" /> Call
              </button>
            </div>
          </motion.div>
        ))}

        {!loading && teachers.length === 0 && (
          <div className="bg-card rounded-xl shadow-card p-10 text-center text-sm text-muted-foreground md:col-span-2 lg:col-span-3">
            No teachers found. Use Add Teacher to create the first faculty account.
          </div>
        )}
      </div>
    </div>
  );
}
