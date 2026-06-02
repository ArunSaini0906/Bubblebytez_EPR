import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";
import { BookOpen, ClipboardList, Calendar, BarChart3, Clock, FileText } from "lucide-react";

const stats = [
  { label: "Attendance", value: "96.4%", icon: ClipboardList, color: "text-[hsl(var(--success))]" },
  { label: "GPA", value: "3.8", icon: BarChart3, color: "text-primary" },
  { label: "Pending Homework", value: "3", icon: FileText, color: "text-[hsl(var(--warning))]" },
  { label: "Next Exam", value: "Mar 20", icon: Calendar, color: "text-[hsl(var(--destructive))]" },
];

const todaySchedule = [
  { time: "08:00", subject: "Mathematics", teacher: "Dr. Jenkins", room: "R-201" },
  { time: "09:00", subject: "Physics", teacher: "Prof. Chen", room: "Lab-3" },
  { time: "10:00", subject: "English", teacher: "Ms. Ross", room: "R-105" },
  { time: "11:00", subject: "Computer Science", teacher: "Mr. Park", room: "CS-Lab" },
  { time: "13:00", subject: "History", teacher: "Mr. Taylor", room: "R-302" },
];

export default function StudentDashboard() {
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Student Dashboard</h1><p className="text-sm text-muted-foreground mt-1">Welcome back, Alex!</p></div>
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
        <h2 className="text-base font-semibold text-foreground mb-4">Today's Schedule</h2>
        <div className="space-y-3">
          {todaySchedule.map((s) => (
            <div key={s.time} className="flex items-center justify-between p-3 bg-background rounded-lg">
              <div className="flex items-center gap-4">
                <span className="text-sm font-mono text-muted-foreground w-12">{s.time}</span>
                <div><p className="text-sm font-medium text-foreground">{s.subject}</p><p className="text-xs text-muted-foreground">{s.teacher} · {s.room}</p></div>
              </div>
            </div>
          ))}
        </div>
      </CardContent></Card>
    </div>
  );
}
