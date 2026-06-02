import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";
import { Users, ClipboardList, CreditCard, BarChart3, Bell } from "lucide-react";

const stats = [
  { label: "Child Attendance", value: "96.4%", icon: ClipboardList, color: "text-[hsl(var(--success))]" },
  { label: "Pending Fees", value: "₹800", icon: CreditCard, color: "text-[hsl(var(--warning))]" },
  { label: "Last Exam Score", value: "92/100", icon: BarChart3, color: "text-primary" },
  { label: "Notifications", value: "3", icon: Bell, color: "text-[hsl(var(--destructive))]" },
];

export default function ParentDashboard() {
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Parent Dashboard</h1><p className="text-sm text-muted-foreground mt-1">Stay updated on your child's progress</p></div>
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
        <h2 className="text-base font-semibold text-foreground mb-2">Child: Alex Thompson</h2>
        <p className="text-sm text-muted-foreground">Grade 10-A · Roll No. 15</p>
      </CardContent></Card>
    </div>
  );
}
