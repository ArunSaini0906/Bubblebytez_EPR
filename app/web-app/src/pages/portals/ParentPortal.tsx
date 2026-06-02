import React from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { ArrowLeft, Bell, GraduationCap } from "lucide-react";

const children = [
  { name: "Aanya Sharma", grade: "10-A", attendance: "98.2%", gpa: "3.8", fees: "Paid" },
  { name: "Rohan Sharma", grade: "7-B", attendance: "95.1%", gpa: "3.5", fees: "Pending" },
];

const notices = [
  { title: "Parent-Teacher Meeting on March 15", date: "Mar 10" },
  { title: "Mid-Term Exam Schedule Released", date: "Mar 08" },
  { title: "Annual Sports Day Registration Open", date: "Mar 05" },
];

export default function ParentPortal() {
  return (
    <div className="min-h-screen bg-background">
      <header className="bg-card shadow-border-bottom px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
            <GraduationCap className="w-5 h-5 text-primary-foreground" />
          </div>
          <span className="font-semibold tracking-tight text-foreground">Bubblebytez - Parent Portal</span>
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
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Welcome, Mrs. Sharma</h1>
          <p className="text-sm text-muted-foreground mt-1">Monitor your children's academic progress</p>
        </div>

        {/* Children Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {children.map((child, i) => (
            <motion.div
              key={child.name}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05, duration: 0.4 }}
              className="bg-card rounded-xl shadow-card p-6"
            >
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center">
                  <span className="text-sm font-semibold text-primary">{child.name[0]}</span>
                </div>
                <div>
                  <p className="text-sm font-medium text-foreground">{child.name}</p>
                  <p className="text-xs text-muted-foreground">Grade {child.grade}</p>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-4 text-center">
                <div className="p-3 bg-background rounded-lg">
                  <p className="text-lg font-semibold tabular-nums text-foreground">{child.gpa}</p>
                  <span className="text-xs text-muted-foreground">GPA</span>
                </div>
                <div className="p-3 bg-background rounded-lg">
                  <p className="text-lg font-semibold tabular-nums text-foreground">{child.attendance}</p>
                  <span className="text-xs text-muted-foreground">Attendance</span>
                </div>
                <div className="p-3 bg-background rounded-lg">
                  <p className={`text-lg font-semibold ${child.fees === "Paid" ? "text-success" : "text-warning"}`}>{child.fees}</p>
                  <span className="text-xs text-muted-foreground">Fees</span>
                </div>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Notices */}
        <div className="bg-card rounded-xl shadow-card p-6">
          <h2 className="text-base font-semibold text-foreground mb-4">School Notices</h2>
          <div className="space-y-3">
            {notices.map((n) => (
              <div key={n.title} className="flex items-center justify-between p-3 bg-background rounded-lg hover:bg-surface-hover transition-colors cursor-pointer">
                <span className="text-sm text-foreground">{n.title}</span>
                <span className="text-xs font-mono text-muted-foreground">{n.date}</span>
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}
