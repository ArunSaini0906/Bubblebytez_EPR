import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Plus } from "lucide-react";

const feeStructure = [
  { id: "FEE-01", name: "Tuition Fee", amount: "₹2,400", frequency: "Quarterly", grades: "All", status: "Active" },
  { id: "FEE-02", name: "Transport Fee", amount: "₹800", frequency: "Monthly", grades: "Bus Users", status: "Active" },
  { id: "FEE-03", name: "Lab Fee", amount: "₹300", frequency: "Annual", grades: "9-12", status: "Active" },
  { id: "FEE-04", name: "Activity Fee", amount: "₹200", frequency: "Semester", grades: "All", status: "Active" },
  { id: "FEE-05", name: "Library Fee", amount: "₹100", frequency: "Annual", grades: "All", status: "Inactive" },
];

export default function FeeManagement() {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Fee Management</h1>
          <p className="text-sm text-muted-foreground mt-1">Configure fee structures and categories</p>
        </div>
        <Button><Plus className="w-4 h-4 mr-2" />Add Fee Type</Button>
      </div>

      <Card>
        <CardHeader><CardTitle>Fee Structure</CardTitle></CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead><TableHead>Fee Name</TableHead><TableHead>Amount</TableHead>
                <TableHead>Frequency</TableHead><TableHead>Applicable</TableHead><TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {feeStructure.map((f) => (
                <TableRow key={f.id}>
                  <TableCell className="font-mono text-xs text-muted-foreground">{f.id}</TableCell>
                  <TableCell className="font-medium text-foreground">{f.name}</TableCell>
                  <TableCell className="tabular-nums text-foreground">{f.amount}</TableCell>
                  <TableCell className="text-muted-foreground">{f.frequency}</TableCell>
                  <TableCell className="text-muted-foreground">{f.grades}</TableCell>
                  <TableCell>
                    <Badge className={f.status === "Active" ? "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]" : ""}>{f.status}</Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </motion.div>
  );
}
