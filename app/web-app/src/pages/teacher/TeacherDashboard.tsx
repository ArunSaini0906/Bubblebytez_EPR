import { motion } from "framer-motion";
import { BookOpen, ClipboardList, Users, Calendar } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

const stats = [
  { label: "My Classes", value: "5", icon: BookOpen, color: "text-primary" },
  { label: "Students", value: "156", icon: Users, color: "text-[hsl(var(--success))]" },
  { label: "Pending Attendance", value: "2", icon: ClipboardList, color: "text-[hsl(var(--warning))]" },
  { label: "Assignments Due", value: "3", icon: Calendar, color: "text-[hsl(var(--destructive))]" },
];

const classes = [
  { name: "Mathematics - 10A", students: 32, time: "08:00 - 09:00", room: "R-201" },
  { name: "Mathematics - 10B", students: 30, time: "09:00 - 10:00", room: "R-201" },
  { name: "Mathematics - 11A", students: 28, time: "11:00 - 12:00", room: "R-305" },
];

export default function TeacherDashboard() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Teacher Dashboard</h1>
        <p className="text-sm text-muted-foreground mt-1">Welcome back! Here's your schedule for today.</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {stats.map((s, i) => (
          <motion.div key={s.label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
            <Card><CardContent className="p-5 flex items-center gap-4">
              <div className="w-11 h-11 rounded-xl bg-muted flex items-center justify-center"><s.icon className={`w-5 h-5 ${s.color}`} /></div>
              <div><p className="text-sm text-muted-foreground">{s.label}</p><p className="text-xl font-bold text-foreground">{s.value}</p></div>
            </CardContent></Card>
          </motion.div>
        ))}
      </div>
      <Card><CardContent className="p-6">
        <h2 className="text-base font-semibold text-foreground mb-4">Today's Classes</h2>
        <div className="space-y-3">
          {classes.map((c) => (
            <div key={c.name} className="flex items-center justify-between p-3 bg-background rounded-lg">
              <div><p className="text-sm font-medium text-foreground">{c.name}</p><p className="text-xs text-muted-foreground">{c.students} students - {c.room}</p></div>
              <span className="text-sm font-mono text-muted-foreground">{c.time}</span>
            </div>
          ))}
        </div>
      </CardContent></Card>
    </div>
  );
}
