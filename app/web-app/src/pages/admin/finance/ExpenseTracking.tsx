import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";

const expenses = [
  { id: "EXP-001", title: "Electricity Bill", category: "Utilities", amount: "₹3,200", date: "Mar 05", status: "Paid" },
  { id: "EXP-002", title: "Science Lab Equipment", category: "Infrastructure", amount: "₹8,500", date: "Mar 03", status: "Paid" },
  { id: "EXP-003", title: "Bus Maintenance", category: "Transport", amount: "₹1,800", date: "Mar 01", status: "Pending" },
  { id: "EXP-004", title: "Sports Day Supplies", category: "Events", amount: "₹2,100", date: "Feb 28", status: "Paid" },
  { id: "EXP-005", title: "Internet Service", category: "Utilities", amount: "₹900", date: "Feb 25", status: "Paid" },
];

export default function ExpenseTracking() {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Expense Tracking</h1>
          <p className="text-sm text-muted-foreground mt-1">Record and manage operational expenses</p>
        </div>
        <Button><Plus className="w-4 h-4 mr-2" />Add Expense</Button>
      </div>
      <Card>
        <CardHeader><CardTitle>Recent Expenses</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>ID</TableHead><TableHead>Title</TableHead><TableHead>Category</TableHead><TableHead>Amount</TableHead><TableHead>Date</TableHead><TableHead>Status</TableHead></TableRow></TableHeader>
            <TableBody>
              {expenses.map((e) => (
                <TableRow key={e.id}>
                  <TableCell className="font-mono text-xs text-muted-foreground">{e.id}</TableCell>
                  <TableCell className="font-medium text-foreground">{e.title}</TableCell>
                  <TableCell><Badge variant="secondary">{e.category}</Badge></TableCell>
                  <TableCell className="tabular-nums text-foreground">{e.amount}</TableCell>
                  <TableCell className="text-muted-foreground">{e.date}</TableCell>
                  <TableCell><Badge className={e.status === "Paid" ? "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]" : "bg-[hsl(var(--warning))] text-[hsl(var(--warning-foreground))]"}>{e.status}</Badge></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </motion.div>
  );
}
