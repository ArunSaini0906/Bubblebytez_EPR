import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";
import { Bus, Package, PieChart, LayoutDashboard } from "lucide-react";

const stats = [
  { label: "Active Tasks", value: "8", icon: LayoutDashboard, color: "text-primary" },
  { label: "Transport Duties", value: "3", icon: Bus, color: "text-[hsl(var(--success))]" },
  { label: "Pending Reports", value: "2", icon: PieChart, color: "text-[hsl(var(--warning))]" },
  { label: "Logistics Items", value: "12", icon: Package, color: "text-[hsl(var(--destructive))]" },
];

export default function StaffDashboard() {
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Staff Dashboard</h1><p className="text-sm text-muted-foreground mt-1">Welcome back! Here's your overview.</p></div>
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
    </div>
  );
}
