import { useParams, useNavigate } from "react-router-dom";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { ArrowLeft, Mail, Phone, MapPin, Calendar, Heart, BookOpen, TrendingUp, CreditCard } from "lucide-react";
import type { StudentRecord } from "@/data/schoolData";
import { useAuthStore } from "@/store/authStore";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { fetchStudent } from "@/lib/api";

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

export default function StudentDetail() {
  const { studentId } = useParams<{ studentId: string }>();
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const basePath = user?.role === "ADMIN" ? "/admin" : "/teacher";
  const [student, setStudent] = useState<StudentRecord | undefined>();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!studentId) return;
    setLoading(true);
    fetchStudent(studentId)
      .then(setStudent)
      .catch(() => setStudent(undefined))
      .finally(() => setLoading(false));
  }, [studentId]);

  if (loading && !student) {
    return <div className="py-20 text-center text-muted-foreground">Loading student...</div>;
  }

  if (!student) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <p className="text-muted-foreground">Student not found</p>
        <Button variant="ghost" className="mt-4" onClick={() => navigate(-1)}>Go Back</Button>
      </div>
    );
  }

  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate(`${basePath}/students/class/${student.className}`)}>
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div className="flex-1">
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">{student.name}</h1>
          <p className="text-sm text-muted-foreground mt-0.5">{student.id} · Class {student.className} · Roll #{student.rollNo}</p>
        </div>
        <span className={`text-xs font-medium px-3 py-1.5 rounded-full ${statusColors[student.status]}`}>{student.status}</span>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: "GPA", value: student.gpa, icon: TrendingUp, color: "text-primary" },
          { label: "Attendance", value: student.attendance, icon: BookOpen, color: "text-primary" },
          { label: "Fee Status", value: student.fees, icon: CreditCard, color: student.fees === "Paid" ? "text-success" : "text-destructive" },
          { label: "Blood Group", value: student.bloodGroup, icon: Heart, color: "text-destructive" },
        ].map((s) => (
          <Card key={s.label}>
            <CardContent className="p-4 flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center shrink-0">
                <s.icon className={`w-5 h-5 ${s.color}`} />
              </div>
              <div>
                <p className="text-lg font-semibold text-foreground">{s.value}</p>
                <p className="text-xs text-muted-foreground">{s.label}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Details */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Personal Info */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Personal Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {[
              { label: "Full Name", value: student.name },
              { label: "Gender", value: student.gender },
              { label: "Date of Birth", value: student.dob ? new Date(student.dob).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" }) : "Not recorded" },
              { label: "Blood Group", value: student.bloodGroup },
              { label: "Admission Date", value: student.admissionDate ? new Date(student.admissionDate).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" }) : "Not recorded" },
            ].map((item) => (
              <div key={item.label} className="flex justify-between items-center text-sm">
                <span className="text-muted-foreground">{item.label}</span>
                <span className="font-medium text-foreground">{item.value}</span>
              </div>
            ))}
            <div className="flex items-start gap-2 text-sm pt-1">
              <MapPin className="w-4 h-4 text-muted-foreground mt-0.5 shrink-0" />
              <span className="text-foreground">{student.address}</span>
            </div>
          </CardContent>
        </Card>

        {/* Parent/Guardian */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Parent / Guardian</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex justify-between items-center text-sm">
              <span className="text-muted-foreground">Name</span>
              <span className="font-medium text-foreground">{student.parentName}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Phone className="w-4 h-4 text-muted-foreground" />
              <span className="text-foreground">{student.parentPhone}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <Mail className="w-4 h-4 text-muted-foreground" />
              <span className="text-foreground">{student.parentEmail}</span>
            </div>

            <div className="pt-4 space-y-2" style={{ boxShadow: "0 -1px 0 hsl(var(--border))" }}>
              <p className="text-xs font-medium text-muted-foreground uppercase tracking-wider pt-3">Academics</p>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Class</span>
                <span className="font-medium text-foreground">{student.className}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Roll Number</span>
                <span className="font-medium text-foreground tabular-nums">{student.rollNo}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">GPA</span>
                <span className="font-semibold text-foreground tabular-nums">{student.gpa}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Attendance</span>
                <span className="font-semibold text-foreground tabular-nums">{student.attendance}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
}
