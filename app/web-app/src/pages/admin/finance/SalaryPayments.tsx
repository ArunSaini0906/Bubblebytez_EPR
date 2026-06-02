import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { IndianRupee } from "lucide-react";

const salaries = [
  { id: "SAL-001", name: "Dr. Sarah Jenkins", role: "Teacher", amount: "₹4,200", month: "Mar 2026", status: "Paid" },
  { id: "SAL-002", name: "Prof. Michael Chen", role: "Teacher", amount: "₹4,000", month: "Mar 2026", status: "Paid" },
  { id: "SAL-003", name: "Robert Wilson", role: "Lab Assistant", amount: "₹2,800", month: "Mar 2026", status: "Pending" },
  { id: "SAL-004", name: "Maria Garcia", role: "Librarian", amount: "₹2,600", month: "Mar 2026", status: "Paid" },
  { id: "SAL-005", name: "Ahmed Hassan", role: "Security", amount: "₹2,200", month: "Mar 2026", status: "Pending" },
];

const sc: Record<string, string> = { Paid: "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]", Pending: "bg-[hsl(var(--warning))] text-[hsl(var(--warning-foreground))]" };

export default function SalaryPayments() {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Salary Payments</h1>
          <p className="text-sm text-muted-foreground mt-1">Process and track staff salary payments</p>
        </div>
        <Button><IndianRupee className="w-4 h-4 mr-2" />Process Payroll</Button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[{ l: "Total Payroll", v: "₹186,000" }, { l: "Paid", v: "₹142,000" }, { l: "Pending", v: "₹44,000" }].map((s) => (
          <Card key={s.l}><CardContent className="p-5"><p className="text-sm text-muted-foreground">{s.l}</p><p className="text-2xl font-semibold tabular-nums text-foreground mt-1">{s.v}</p></CardContent></Card>
        ))}
      </div>
      <Card>
        <CardHeader><CardTitle>Salary Records</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>ID</TableHead><TableHead>Name</TableHead><TableHead>Role</TableHead><TableHead>Amount</TableHead><TableHead>Month</TableHead><TableHead>Status</TableHead></TableRow></TableHeader>
            <TableBody>
              {salaries.map((s) => (
                <TableRow key={s.id}>
                  <TableCell className="font-mono text-xs text-muted-foreground">{s.id}</TableCell>
                  <TableCell className="font-medium text-foreground">{s.name}</TableCell>
                  <TableCell className="text-muted-foreground">{s.role}</TableCell>
                  <TableCell className="tabular-nums text-foreground">{s.amount}</TableCell>
                  <TableCell className="text-muted-foreground">{s.month}</TableCell>
                  <TableCell><Badge className={sc[s.status]}>{s.status}</Badge></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </motion.div>
  );
}
