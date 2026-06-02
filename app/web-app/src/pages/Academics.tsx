import React from "react";
import { BookOpen, Calendar, Clock, FileText } from "lucide-react";
import { motion } from "framer-motion";

const schedule = [
  { time: "08:00", class: "10-A", subject: "Mathematics", teacher: "Dr. Sarah Jenkins", room: "R-201" },
  { time: "09:00", class: "10-B", subject: "Physics", teacher: "Prof. Michael Chen", room: "Lab-3" },
  { time: "10:00", class: "11-A", subject: "English", teacher: "Ms. Emily Ross", room: "R-105" },
  { time: "11:00", class: "9-A", subject: "Biology", teacher: "Mrs. Lakshmi Rao", room: "Lab-1" },
  { time: "12:00", class: "12-A", subject: "Computer Science", teacher: "Mr. David Park", room: "CS-Lab" },
  { time: "13:00", class: "8-A", subject: "History", teacher: "Mr. Robert Taylor", room: "R-302" },
];

const examSchedule = [
  { subject: "Mathematics", date: "Mar 20", grade: "10", duration: "3 hrs" },
  { subject: "Physics", date: "Mar 22", grade: "11", duration: "3 hrs" },
  { subject: "English", date: "Mar 24", grade: "All", duration: "2.5 hrs" },
  { subject: "Biology", date: "Mar 26", grade: "9, 10", duration: "3 hrs" },
];

export default function Academics() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Academics</h1>
        <p className="text-sm text-muted-foreground mt-1">Class schedules, curriculum, and examination management</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: "Active Classes", value: "48", icon: BookOpen },
          { label: "Today's Periods", value: "36", icon: Clock },
          { label: "Upcoming Exams", value: "4", icon: FileText },
          { label: "Avg Class Size", value: "32", icon: Calendar },
        ].map((stat, i) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.4 }}
            className="bg-card p-5 rounded-xl shadow-card"
          >
            <div className="p-2 bg-background rounded-lg w-fit mb-3">
              <stat.icon className="w-4 h-4 text-muted-foreground" />
            </div>
            <span className="text-sm text-muted-foreground">{stat.label}</span>
            <p className="text-2xl font-semibold tracking-tight tabular-nums text-foreground mt-1">{stat.value}</p>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Today's Schedule */}
        <div className="lg:col-span-2 bg-card rounded-xl shadow-card overflow-hidden">
          <div className="px-6 py-4 shadow-border-bottom">
            <h2 className="text-base font-semibold text-foreground">Today's Schedule</h2>
          </div>
          <table className="w-full">
            <thead>
              <tr className="shadow-border-bottom">
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Time</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Class</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Subject</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Teacher</th>
                <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Room</th>
              </tr>
            </thead>
            <tbody>
              {schedule.map((s) => (
                <tr key={s.time} className="shadow-border-bottom hover:bg-surface-hover transition-colors">
                  <td className="px-6 py-4 text-sm font-mono tabular-nums text-muted-foreground">{s.time}</td>
                  <td className="px-6 py-4 text-sm font-medium text-foreground">{s.class}</td>
                  <td className="px-6 py-4 text-sm text-foreground">{s.subject}</td>
                  <td className="px-6 py-4 text-sm text-muted-foreground">{s.teacher}</td>
                  <td className="px-6 py-4 text-sm font-mono text-muted-foreground">{s.room}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Exam Schedule */}
        <div className="bg-card rounded-xl shadow-card p-6">
          <h2 className="text-base font-semibold text-foreground mb-4">Upcoming Exams</h2>
          <div className="space-y-3">
            {examSchedule.map((exam) => (
              <div key={exam.subject} className="p-3 bg-background rounded-lg">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-sm font-medium text-foreground">{exam.subject}</span>
                  <span className="text-xs font-mono text-muted-foreground">{exam.date}</span>
                </div>
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>Grade {exam.grade}</span>
                  <span>{exam.duration}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
