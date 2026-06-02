import React from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { GraduationCap, Users, BookOpen, ClipboardCheck, ArrowLeft, Bell, CheckCircle, XCircle } from "lucide-react";

const myClasses = [
  { time: "08:00", class: "10-A", subject: "Mathematics", students: 32, room: "R-201" },
  { time: "09:00", class: "10-B", subject: "Mathematics", students: 30, room: "R-202" },
  { time: "11:00", class: "11-A", subject: "Mathematics", students: 28, room: "R-301" },
];

const attendanceToday = [
  { name: "Aanya Sharma", roll: "01", present: true },
  { name: "Ethan Brooks", roll: "02", present: true },
  { name: "Sofia Martinez", roll: "03", present: false },
  { name: "James Wilson", roll: "04", present: true },
  { name: "Priya Patel", roll: "05", present: true },
  { name: "Lucas Anderson", roll: "06", present: false },
];

export default function TeacherPortal() {
  return (
    <div className="min-h-screen bg-background">
      <header className="bg-card shadow-border-bottom px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
            <GraduationCap className="w-5 h-5 text-primary-foreground" />
          </div>
          <span className="font-semibold tracking-tight text-foreground">Bubblebytez - Teacher Portal</span>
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
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Good Morning, Dr. Jenkins</h1>
          <p className="text-sm text-muted-foreground mt-1">Department of Mathematics</p>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: "My Classes", value: "3", icon: BookOpen },
            { label: "Total Students", value: "90", icon: Users },
            { label: "Attendance Today", value: "93%", icon: ClipboardCheck },
            { label: "Pending Grades", value: "12", icon: GraduationCap },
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
              {myClasses.map((c) => (
                <div key={c.time + c.class} className="flex items-center gap-4 p-3 bg-background rounded-lg">
                  <span className="text-sm font-mono tabular-nums text-muted-foreground w-12">{c.time}</span>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-foreground">Class {c.class}</p>
                    <p className="text-xs text-muted-foreground">{c.students} students · {c.room}</p>
                  </div>
                  <button className="text-xs text-primary font-medium px-3 py-1.5 bg-surface-active rounded-lg hover:bg-primary hover:text-primary-foreground transition-colors">
                    Mark Attendance
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Attendance */}
          <div className="bg-card rounded-xl shadow-card p-6">
            <h2 className="text-base font-semibold text-foreground mb-4">Attendance — 10-A</h2>
            <div className="space-y-2">
              {attendanceToday.map((s) => (
                <div key={s.roll} className="flex items-center justify-between p-2.5 bg-background rounded-lg">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-mono text-muted-foreground w-6">{s.roll}</span>
                    <span className="text-sm text-foreground">{s.name}</span>
                  </div>
                  {s.present ? (
                    <CheckCircle className="w-5 h-5 text-success" />
                  ) : (
                    <XCircle className="w-5 h-5 text-destructive" />
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
