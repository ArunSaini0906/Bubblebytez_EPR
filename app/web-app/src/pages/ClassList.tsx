import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { Users, GraduationCap, DoorOpen, ChevronRight, Plus, AlertCircle, Loader2 } from "lucide-react";
import type { ClassInfo } from "@/data/schoolData";
import { useAuthStore } from "@/store/authStore";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { fetchClasses } from "@/lib/api";
import { useEffect, useState } from "react";

export default function ClassList() {
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const basePath = user?.role === "ADMIN" ? "/admin" : "/teacher";
  const [classes, setClasses] = useState<ClassInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    fetchClasses()
      .then((rows) => {
        console.info("[Bubblebytez Admin] Loaded class groups", rows.length);
        setClasses(rows);
      })
      .catch((err) => {
        const message = err instanceof Error ? err.message : "Unable to load class groups";
        console.error("[Bubblebytez Admin] Class fetch failed", err);
        setError(message);
        setClasses([]);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Students by Class</h1>
          <p className="text-sm text-muted-foreground mt-1">Select a class to view enrolled students</p>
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

      {/* Summary stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "Total Classes", value: classes.length, icon: DoorOpen },
          { label: "Total Students", value: classes.reduce((a, c) => a + c.totalStudents, 0), icon: Users },
          { label: "Grades", value: new Set(classes.map((c) => c.grade)).size, icon: GraduationCap },
          { label: "Sections", value: classes.length, icon: DoorOpen },
        ].map((s, i) => (
          <motion.div key={s.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}>
            <Card>
              <CardContent className="p-4 flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center shrink-0">
                  <s.icon className="w-5 h-5 text-primary" />
                </div>
                <div>
                  <p className="text-2xl font-semibold tabular-nums text-foreground">{s.value}</p>
                  <p className="text-xs text-muted-foreground">{s.label}</p>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Class grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {classes.map((cls, i) => (
          <motion.div
            key={cls.name}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.03, duration: 0.35 }}
          >
            <Card
              className="cursor-pointer hover:shadow-card-hover transition-shadow group"
              onClick={() => navigate(`${basePath}/students/class/${cls.name}`)}
            >
              <CardContent className="p-5">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
                      <span className="text-lg font-bold text-primary">{cls.name}</span>
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">Class {cls.name}</p>
                      <p className="text-xs text-muted-foreground">Room {cls.room}</p>
                    </div>
                  </div>
                  <ChevronRight className="w-5 h-5 text-muted-foreground group-hover:text-primary transition-colors" />
                </div>
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div>
                    <p className="text-muted-foreground text-xs">Students</p>
                    <p className="font-semibold tabular-nums text-foreground">{cls.totalStudents}</p>
                  </div>
                  <div>
                    <p className="text-muted-foreground text-xs">Class Teacher</p>
                    <p className="font-medium text-foreground text-xs truncate">{cls.classTeacher}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
        {loading && (
          <Card className="sm:col-span-2 lg:col-span-3">
            <CardContent className="p-10 text-center text-sm text-muted-foreground">
              <Loader2 className="mx-auto mb-3 h-5 w-5 animate-spin" />
              Loading class groups...
            </CardContent>
          </Card>
        )}
        {!loading && !classes.length && (
          <Card className="sm:col-span-2 lg:col-span-3">
            <CardContent className="p-10 text-center text-sm text-muted-foreground">
              No class groups found. Use Add Student to create the first student and populate this view.
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
