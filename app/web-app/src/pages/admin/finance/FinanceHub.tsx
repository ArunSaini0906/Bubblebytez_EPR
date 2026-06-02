import { motion } from "framer-motion";
import { Wallet, CreditCard, Receipt, TrendingUp, Users, ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";

const modules = [
  { title: "Fee Management", desc: "Configure fee structures and categories", icon: Wallet, url: "/admin/finance/fees", color: "text-primary" },
  { title: "Fee Collection", desc: "Track and collect student fees", icon: CreditCard, url: "/admin/finance/collection", color: "text-[hsl(var(--success))]" },
  { title: "Salary Payments", desc: "Process staff and teacher salaries", icon: Users, url: "/admin/finance/salaries", color: "text-[hsl(var(--warning))]" },
  { title: "Expense Tracking", desc: "Record and manage operational expenses", icon: Receipt, url: "/admin/finance/expenses", color: "text-[hsl(var(--destructive))]" },
  { title: "Financial Reports", desc: "Generate monthly reports and analytics", icon: TrendingUp, url: "/admin/finance/reports", color: "text-purple-500" },
];

const summary = [
  { label: "Total Revenue", value: "₹482,000", trend: "+8.2%" },
  { label: "Pending Fees", value: "₹24,500", trend: "-3.1%" },
  { label: "Salary Outflow", value: "₹186,000", trend: "+2.4%" },
  { label: "Net Balance", value: "₹271,500", trend: "+5.8%" },
];

export default function FinanceHub() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Finance Management</h1>
        <p className="text-sm text-muted-foreground mt-1">Manage fees, salaries, expenses, and financial reports</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {summary.map((s, i) => (
          <motion.div key={s.label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }} className="bg-card p-5 rounded-xl shadow-card">
            <span className="text-sm text-muted-foreground">{s.label}</span>
            <p className="text-2xl font-semibold tabular-nums text-foreground mt-1">{s.value}</p>
            <span className="text-xs text-success font-medium">{s.trend}</span>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {modules.map((m, i) => (
          <motion.div key={m.title} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 + i * 0.05 }}>
            <Link to={m.url} className="block bg-card p-6 rounded-xl shadow-card hover:shadow-card-hover transition-all group">
              <div className={`w-10 h-10 rounded-lg bg-muted flex items-center justify-center mb-4 ${m.color}`}>
                <m.icon className="w-5 h-5" />
              </div>
              <h3 className="font-semibold text-foreground mb-1">{m.title}</h3>
              <p className="text-sm text-muted-foreground mb-3">{m.desc}</p>
              <span className="text-sm text-primary font-medium flex items-center group-hover:gap-2 transition-all">
                Open <ChevronRight className="w-4 h-4" />
              </span>
            </Link>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
