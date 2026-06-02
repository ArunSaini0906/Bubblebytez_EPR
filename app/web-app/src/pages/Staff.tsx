import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Search, Plus, UserCog, Phone, Mail, MoreHorizontal, AlertCircle, Loader2 } from "lucide-react";
import { fetchUsers } from "@/lib/api";
import type { User } from "@/store/authStore";

export default function Staff() {
  const [staff, setStaff] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    fetchUsers("STAFF")
      .then((rows) => {
        console.info("[Bubblebytez Admin] Loaded staff", rows.length);
        setStaff(rows);
      })
      .catch((err) => {
        const message = err instanceof Error ? err.message : "Unable to load staff";
        console.error("[Bubblebytez Admin] Staff fetch failed", err);
        setError(message);
        setStaff([]);
      })
      .finally(() => setLoading(false));
  }, []);

  const filtered = staff.filter((member) => {
    const query = search.toLowerCase();
    return (
      member.name.toLowerCase().includes(query) ||
      member.email.toLowerCase().includes(query) ||
      (member.location || "").toLowerCase().includes(query)
    );
  });

  const departmentCount = new Set(staff.map((member) => member.location || "General")).size;

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Staff Management</h1>
          <p className="text-muted-foreground text-sm mt-1">Manage non-teaching staff accounts from PostgreSQL</p>
        </div>
        <Button onClick={() => window.location.href = "/admin/staff/new"}><Plus className="w-4 h-4 mr-2" />Add Staff</Button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Staff", value: staff.length.toString(), change: "from database" },
          { label: "Active", value: staff.length.toString(), change: "ready to sign in" },
          { label: "On Leave", value: "0", change: "not tracked yet" },
          { label: "Departments", value: departmentCount.toString(), change: "assigned areas" },
        ].map((s) => (
          <Card key={s.label}>
            <CardContent className="p-5">
              <p className="text-sm text-muted-foreground">{s.label}</p>
              <p className="text-2xl font-bold text-foreground mt-1">{s.value}</p>
              <p className="text-xs text-muted-foreground mt-1">{s.change}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between gap-4">
            <CardTitle className="text-lg">Staff Directory</CardTitle>
            <div className="relative w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search staff..." className="pl-9" />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Department</TableHead>
                <TableHead>Email</TableHead>
                <TableHead>Contact</TableHead>
                <TableHead>Status</TableHead>
                <TableHead></TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading && (
                <TableRow>
                  <TableCell colSpan={7} className="py-12 text-center text-sm text-muted-foreground">
                    <Loader2 className="mx-auto mb-3 h-5 w-5 animate-spin" />
                    Loading staff...
                  </TableCell>
                </TableRow>
              )}
              {!loading && filtered.map((member) => (
                <TableRow key={member.id}>
                  <TableCell className="font-mono text-xs text-muted-foreground">STF-{member.id}</TableCell>
                  <TableCell>
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center">
                        <UserCog className="w-4 h-4 text-primary" />
                      </div>
                      <span className="font-medium text-foreground">{member.name}</span>
                    </div>
                  </TableCell>
                  <TableCell className="text-muted-foreground">{member.location || "General"}</TableCell>
                  <TableCell className="text-muted-foreground">{member.email}</TableCell>
                  <TableCell>
                    <div className="flex gap-2">
                      <Phone className="w-3.5 h-3.5 text-muted-foreground" />
                      <Mail className="w-3.5 h-3.5 text-muted-foreground" />
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge className="bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]">
                      Active
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Button variant="ghost" size="icon"><MoreHorizontal className="w-4 h-4" /></Button>
                  </TableCell>
                </TableRow>
              ))}
              {!loading && filtered.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7} className="py-12 text-center text-sm text-muted-foreground">
                    No staff found. Use Add Staff to create the first staff account.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </motion.div>
  );
}
