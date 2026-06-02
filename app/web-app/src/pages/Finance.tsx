import React from "react";
import { motion } from "framer-motion";
import { IndianRupee, TrendingUp, TrendingDown, AlertCircle, Download, ChevronRight } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";

const monthlyData = [
  { month: "Jul", collected: 85000, pending: 12000 },
  { month: "Aug", collected: 92000, pending: 8000 },
  { month: "Sep", collected: 78000, pending: 18000 },
  { month: "Oct", collected: 95000, pending: 5000 },
  { month: "Nov", collected: 88000, pending: 14000 },
  { month: "Dec", collected: 98000, pending: 3000 },
];

const feeBreakdown = [
  { name: "Tuition", value: 65, color: "hsl(221, 83%, 53%)" },
  { name: "Transport", value: 15, color: "hsl(142, 71%, 45%)" },
  { name: "Activities", value: 12, color: "hsl(38, 92%, 50%)" },
  { name: "Other", value: 8, color: "hsl(215, 16%, 47%)" },
];

const recentTransactions = [
  { id: "TXN-9821", student: "Aanya Sharma", amount: "₹2,400", type: "Tuition Fee", date: "Mar 10, 2026", status: "Completed" },
  { id: "TXN-9820", student: "Ethan Brooks", amount: "₹800", type: "Transport Fee", date: "Mar 10, 2026", status: "Pending" },
  { id: "TXN-9819", student: "Sofia Martinez", amount: "₹2,400", type: "Tuition Fee", date: "Mar 09, 2026", status: "Completed" },
  { id: "TXN-9818", student: "James Wilson", amount: "₹3,200", type: "Tuition + Activity", date: "Mar 08, 2026", status: "Overdue" },
  { id: "TXN-9817", student: "Priya Patel", amount: "₹2,400", type: "Tuition Fee", date: "Mar 08, 2026", status: "Completed" },
];

const statusColors: Record<string, string> = {
  Completed: "bg-success/10 text-success",
  Pending: "bg-warning/10 text-warning",
  Overdue: "bg-destructive/10 text-destructive",
};

export default function Finance() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Finance</h1>
          <p className="text-sm text-muted-foreground mt-1">Fee collection, revenue tracking, and financial reports</p>
        </div>
        <button className="flex items-center gap-2 bg-card text-foreground px-4 py-2.5 rounded-lg text-sm font-medium shadow-card hover:shadow-card-hover transition-all">
          <Download className="w-4 h-4" />
          Export Report
        </button>
      </div>

      {/* Finance Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: "Total Revenue", value: "₹482,000", trend: "+8.2%", positive: true, icon: IndianRupee },
          { label: "Collected This Month", value: "₹98,000", trend: "+12.4%", positive: true, icon: TrendingUp },
          { label: "Pending Fees", value: "₹24,500", trend: "-3.1%", positive: true, icon: AlertCircle },
          { label: "Overdue", value: "₹8,200", trend: "+1.5%", positive: false, icon: TrendingDown },
        ].map((m, i) => (
          <motion.div
            key={m.label}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.4 }}
            className="bg-card p-5 rounded-xl shadow-card"
          >
            <div className="flex justify-between items-start mb-3">
              <div className="p-2 bg-background rounded-lg">
                <m.icon className="w-4 h-4 text-muted-foreground" />
              </div>
              <span className={`text-xs font-medium px-2 py-1 rounded-full ${m.positive ? "bg-success/10 text-success" : "bg-destructive/10 text-destructive"}`}>
                {m.trend}
              </span>
            </div>
            <span className="text-sm text-muted-foreground">{m.label}</span>
            <p className="text-2xl font-semibold tracking-tight tabular-nums text-foreground mt-1">{m.value}</p>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Collection Chart */}
        <div className="lg:col-span-2 bg-card rounded-xl shadow-card p-6">
          <h2 className="text-base font-semibold text-foreground mb-6">Fee Collection Trend</h2>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={monthlyData} barGap={4}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(214, 32%, 91%)" vertical={false} />
              <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(215, 16%, 47%)" }} />
              <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(215, 16%, 47%)" }} tickFormatter={(v) => `₹${v / 1000}k`} />
              <Tooltip contentStyle={{ backgroundColor: "hsl(0, 0%, 100%)", border: "none", borderRadius: "8px", boxShadow: "0 4px 16px rgba(0,0,0,0.08)", fontSize: "13px" }} />
              <Bar dataKey="collected" fill="hsl(142, 71%, 45%)" radius={[4, 4, 0, 0]} name="Collected" />
              <Bar dataKey="pending" fill="hsl(38, 92%, 50%, 0.4)" radius={[4, 4, 0, 0]} name="Pending" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Fee Breakdown */}
        <div className="bg-card rounded-xl shadow-card p-6">
          <h2 className="text-base font-semibold text-foreground mb-6">Fee Breakdown</h2>
          <ResponsiveContainer width="100%" height={180}>
            <PieChart>
              <Pie data={feeBreakdown} cx="50%" cy="50%" innerRadius={50} outerRadius={75} paddingAngle={4} dataKey="value">
                {feeBreakdown.map((entry, index) => (
                  <Cell key={index} fill={entry.color} />
                ))}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
          <div className="space-y-2 mt-4">
            {feeBreakdown.map((item) => (
              <div key={item.name} className="flex items-center justify-between text-sm">
                <div className="flex items-center gap-2">
                  <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                  <span className="text-muted-foreground">{item.name}</span>
                </div>
                <span className="font-mono tabular-nums text-foreground">{item.value}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Transactions Table */}
      <div className="bg-card rounded-xl shadow-card overflow-hidden">
        <div className="px-6 py-4 flex items-center justify-between shadow-border-bottom">
          <h2 className="text-base font-semibold text-foreground">Recent Transactions</h2>
          <button className="text-sm text-primary font-medium flex items-center hover:underline">
            View All <ChevronRight className="w-4 h-4 ml-0.5" />
          </button>
        </div>
        <table className="w-full">
          <thead>
            <tr className="shadow-border-bottom">
              <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Transaction ID</th>
              <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Student</th>
              <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Type</th>
              <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Amount</th>
              <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Date</th>
              <th className="text-left text-xs font-medium text-muted-foreground uppercase tracking-wider px-6 py-3">Status</th>
            </tr>
          </thead>
          <tbody>
            {recentTransactions.map((txn) => (
              <tr key={txn.id} className="shadow-border-bottom hover:bg-surface-hover transition-colors cursor-pointer">
                <td className="px-6 py-4 text-sm font-mono text-muted-foreground">{txn.id}</td>
                <td className="px-6 py-4 text-sm font-medium text-foreground">{txn.student}</td>
                <td className="px-6 py-4 text-sm text-muted-foreground">{txn.type}</td>
                <td className="px-6 py-4 text-sm font-mono tabular-nums text-foreground">{txn.amount}</td>
                <td className="px-6 py-4 text-sm text-muted-foreground">{txn.date}</td>
                <td className="px-6 py-4">
                  <span className={`text-xs font-medium px-2 py-1 rounded-full ${statusColors[txn.status]}`}>{txn.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
