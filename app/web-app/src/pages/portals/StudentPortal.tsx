import React from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { GraduationCap, BookOpen, Calendar, FileText, Clock, ArrowLeft, Bell } from "lucide-react";

const todayClasses = [
  { time: "08:00", subject: "Mathematics", teacher: "Dr. Sarah Jenkins", room: "R-201" },
  { time: "09:00", subject: "Physics", teacher: "Prof. Michael Chen", room: "Lab-3" },
  { time: "10:00", subject: "English", teacher: "Ms. Emily Ross", room: "R-105" },
  { time: "11:30", subject: "Computer Science", teacher: "Mr. David Park", room: "CS-Lab" },
];

const assignments = [
  { subject: "Mathematics", title: "Chapter 8 Problems", due: "Mar 14", status: "Pending" },
  { subject: "English", title: "Essay: Climate Change", due: "Mar 16", status: "Submitted" },
  { subject: "Physics", title: "Lab Report: Optics", due: "Mar 18", status: "Pending" },
];

export default function StudentPortal() {
  return (
    <div className="min-h-screen bg-background">
      <header className="bg-card shadow-border-bottom px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
            <GraduationCap className="w-5 h-5 text-primary-foreground" />
          </div>
          <span className="font-semibold tracking-tight text-foreground">Bubblebytez - Student Portal</span>
        </div>
        <div className="flex items-center gap-4">
          <Link to="/" className="text-sm text-primary flex items-center gap-1 hover:underline">
            <ArrowLeft className="w-4 h-4" /> Admin
          </Link>
          <button className="relative p-2 text-muted-foreground hover:text-foreground rounded-full hover:bg-surface-hover transition-colors">
            <Bell className="w-5 h-5" />
          </button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto p-8 space-y-8">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Hi, Aanya 👋</h1>
          <p className="text-sm text-muted-foreground mt-1">Grade 10-A · Roll No. STU-2847</p>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: "GPA", value: "3.8", icon: BookOpen },
            { label: "Attendance", value: "98.2%", icon: Calendar },
            { label: "Assignments Due", value: "2", icon: FileText },
            { label: "Classes Today", value: "4", icon: Clock },
          ].map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05, duration: 0.4 }}
              className="bg-card p-4 rounded-xl shadow-card text-center"
            >
              <stat.icon className="w-5 h-5 text-muted-foreground mx-auto mb-2" />
              <p className="text-xl font-semibold tabular-nums text-foreground">{stat.value}</p>
              <span className="text-xs text-muted-foreground">{stat.label}</span>
            </motion.div>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Today's Schedule */}
          <div className="bg-card rounded-xl shadow-card p-6">
            <h2 className="text-base font-semibold text-foreground mb-4">Today's Classes</h2>
            <div className="space-y-3">
              {todayClasses.map((c) => (
                <div key={c.time} className="flex items-center gap-4 p-3 bg-background rounded-lg">
                  <span className="text-sm font-mono tabular-nums text-muted-foreground w-12">{c.time}</span>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-foreground">{c.subject}</p>
                    <p className="text-xs text-muted-foreground">{c.teacher} · {c.room}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Assignments */}
          <div className="bg-card rounded-xl shadow-card p-6">
            <h2 className="text-base font-semibold text-foreground mb-4">Assignments</h2>
            <div className="space-y-3">
              {assignments.map((a) => (
                <div key={a.title} className="flex items-center justify-between p-3 bg-background rounded-lg">
                  <div>
                    <p className="text-sm font-medium text-foreground">{a.title}</p>
                    <p className="text-xs text-muted-foreground">{a.subject} · Due {a.due}</p>
                  </div>
                  <span className={`text-xs font-medium px-2 py-1 rounded-full ${a.status === "Submitted" ? "bg-success/10 text-success" : "bg-warning/10 text-warning"}`}>
                    {a.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
