import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Plus, AlertTriangle, IndianRupee, Clock } from "lucide-react";

const liabilities = [
  { id: "LB-001", title: "School Building Loan", description: "Bank loan for new wing construction", amount: "₹250,000", due_date: "Jun 2026", status: "Unpaid" },
  { id: "LB-002", title: "Lab Equipment Vendor", description: "Outstanding payment to LabTech Inc", amount: "₹12,400", due_date: "Apr 2026", status: "Partial" },
  { id: "LB-003", title: "Pending Teacher Salaries", description: "March salary for 5 new hires", amount: "₹22,000", due_date: "Mar 30", status: "Unpaid" },
  { id: "LB-004", title: "Bus Fleet Financing", description: "Monthly installment for 3 new buses", amount: "₹8,500", due_date: "Mar 25", status: "Unpaid" },
  { id: "LB-005", title: "Software License", description: "Annual ERP software renewal", amount: "₹4,200", due_date: "Feb 2026", status: "Paid" },
  { id: "LB-006", title: "Cafeteria Supplier", description: "Monthly food supplies outstanding", amount: "₹3,800", due_date: "Mar 15", status: "Partial" },
];

const sc: Record<string, string> = {
  Paid: "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]",
  Unpaid: "bg-[hsl(var(--destructive))] text-[hsl(var(--destructive-foreground))]",
  Partial: "bg-[hsl(var(--warning))] text-[hsl(var(--warning-foreground))]",
};

const stats = [
  { label: "Total Liabilities", value: "₹300,900", icon: IndianRupee, color: "text-[hsl(var(--destructive))]" },
  { label: "Overdue", value: "₹34,700", icon: AlertTriangle, color: "text-[hsl(var(--warning))]" },
  { label: "Due This Month", value: "₹34,300", icon: Clock, color: "text-primary" },
];

export default function Liabilities() {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Liabilities</h1>
          <p className="text-sm text-muted-foreground mt-1">Track loans, vendor payments, and outstanding balances</p>
        </div>
        <Button><Plus className="w-4 h-4 mr-2" />Add Liability</Button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <CardContent className="p-5 flex items-center gap-4">
              <div className="w-11 h-11 rounded-xl bg-muted flex items-center justify-center">
                <s.icon className={`w-5 h-5 ${s.color}`} />
              </div>
              <div>
                <p className="text-sm text-muted-foreground">{s.label}</p>
                <p className="text-xl font-bold tabular-nums text-foreground">{s.value}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader><CardTitle>All Liabilities</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead><TableHead>Title</TableHead><TableHead>Description</TableHead>
                <TableHead>Amount</TableHead><TableHead>Due Date</TableHead><TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {liabilities.map((l) => (
                <TableRow key={l.id}>
                  <TableCell className="font-mono text-xs text-muted-foreground">{l.id}</TableCell>
                  <TableCell className="font-medium text-foreground">{l.title}</TableCell>
                  <TableCell className="text-muted-foreground text-sm">{l.description}</TableCell>
                  <TableCell className="tabular-nums text-foreground">{l.amount}</TableCell>
                  <TableCell className="text-muted-foreground">{l.due_date}</TableCell>
                  <TableCell><Badge className={sc[l.status]}>{l.status}</Badge></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </motion.div>
  );
}
