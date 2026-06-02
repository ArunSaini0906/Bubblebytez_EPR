import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Search } from "lucide-react";

const collections = [
  { id: "COL-001", student: "Aanya Sharma", grade: "10-A", amount: "₹2,400", type: "Tuition", date: "Mar 10", status: "Paid" },
  { id: "COL-002", student: "Ethan Brooks", grade: "10-B", amount: "₹800", type: "Transport", date: "Mar 10", status: "Pending" },
  { id: "COL-003", student: "James Wilson", grade: "11-A", amount: "₹2,700", type: "Tuition + Lab", date: "Mar 08", status: "Overdue" },
  { id: "COL-004", student: "Sofia Martinez", grade: "9-A", amount: "₹2,400", type: "Tuition", date: "Mar 09", status: "Paid" },
  { id: "COL-005", student: "Priya Patel", grade: "12-B", amount: "₹2,400", type: "Tuition", date: "Mar 08", status: "Paid" },
];

const sc: Record<string, string> = { Paid: "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]", Pending: "bg-[hsl(var(--warning))] text-[hsl(var(--warning-foreground))]", Overdue: "bg-[hsl(var(--destructive))] text-[hsl(var(--destructive-foreground))]" };

export default function FeeCollection() {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Fee Collection</h1>
        <p className="text-sm text-muted-foreground mt-1">Track and collect student fees</p>
      </div>
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle>Collections</CardTitle>
            <div className="relative w-64"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" /><Input placeholder="Search..." className="pl-9" /></div>
          </div>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>ID</TableHead><TableHead>Student</TableHead><TableHead>Grade</TableHead><TableHead>Type</TableHead><TableHead>Amount</TableHead><TableHead>Date</TableHead><TableHead>Status</TableHead></TableRow></TableHeader>
            <TableBody>
              {collections.map((c) => (
                <TableRow key={c.id}>
                  <TableCell className="font-mono text-xs text-muted-foreground">{c.id}</TableCell>
                  <TableCell className="font-medium text-foreground">{c.student}</TableCell>
                  <TableCell className="text-muted-foreground">{c.grade}</TableCell>
                  <TableCell className="text-muted-foreground">{c.type}</TableCell>
                  <TableCell className="tabular-nums text-foreground">{c.amount}</TableCell>
                  <TableCell className="text-muted-foreground">{c.date}</TableCell>
                  <TableCell><Badge className={sc[c.status]}>{c.status}</Badge></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </motion.div>
  );
}
