import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";
import { Download } from "lucide-react";

const monthlyData = [
  { month: "Jul", revenue: 85000, expenses: 62000 },
  { month: "Aug", revenue: 92000, expenses: 68000 },
  { month: "Sep", revenue: 78000, expenses: 71000 },
  { month: "Oct", revenue: 95000, expenses: 65000 },
  { month: "Nov", revenue: 88000, expenses: 70000 },
  { month: "Dec", revenue: 98000, expenses: 72000 },
];

const categories = [
  { name: "Tuition", value: 65, color: "hsl(221, 83%, 53%)" },
  { name: "Transport", value: 15, color: "hsl(142, 71%, 45%)" },
  { name: "Salaries", value: 45, color: "hsl(38, 92%, 50%)" },
  { name: "Operations", value: 20, color: "hsl(348, 83%, 47%)" },
];

export default function FinancialReports() {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Financial Reports</h1>
          <p className="text-sm text-muted-foreground mt-1">Monthly financial overview and analytics</p>
        </div>
        <button className="flex items-center gap-2 bg-card text-foreground px-4 py-2.5 rounded-lg text-sm font-medium shadow-card hover:shadow-card-hover transition-all">
          <Download className="w-4 h-4" /> Export
        </button>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <CardContent className="p-6">
            <h2 className="text-base font-semibold text-foreground mb-6">Revenue vs Expenses</h2>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={monthlyData} barGap={4}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }} tickFormatter={(v) => `₹${v / 1000}k`} />
                <Tooltip />
                <Bar dataKey="revenue" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} name="Revenue" />
                <Bar dataKey="expenses" fill="hsl(var(--destructive))" radius={[4, 4, 0, 0]} name="Expenses" opacity={0.6} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6">
            <h2 className="text-base font-semibold text-foreground mb-6">Distribution</h2>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart><Pie data={categories} cx="50%" cy="50%" innerRadius={50} outerRadius={75} paddingAngle={4} dataKey="value">
                {categories.map((e, i) => <Cell key={i} fill={e.color} />)}
              </Pie></PieChart>
            </ResponsiveContainer>
            <div className="space-y-2 mt-4">
              {categories.map((c) => (
                <div key={c.name} className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2"><div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: c.color }} /><span className="text-muted-foreground">{c.name}</span></div>
                  <span className="tabular-nums text-foreground">{c.value}%</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
}
