import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Search, Plus, BookOpen, BookMarked, Clock, AlertTriangle } from "lucide-react";

const books = [
  { id: "BK001", title: "Introduction to Physics", author: "Dr. Richard Feynman", category: "Science", isbn: "978-0-123456-01", copies: 12, available: 8, status: "Available" },
  { id: "BK002", title: "World History Vol. 1", author: "Howard Zinn", category: "History", isbn: "978-0-123456-02", copies: 8, available: 2, status: "Low Stock" },
  { id: "BK003", title: "Calculus Made Easy", author: "Silvanus Thompson", category: "Mathematics", isbn: "978-0-123456-03", copies: 15, available: 15, status: "Available" },
  { id: "BK004", title: "English Literature", author: "Jane Austen", category: "Literature", isbn: "978-0-123456-04", copies: 10, available: 0, status: "Unavailable" },
  { id: "BK005", title: "Computer Science Basics", author: "Donald Knuth", category: "Technology", isbn: "978-0-123456-05", copies: 6, available: 4, status: "Available" },
  { id: "BK006", title: "Biology Fundamentals", author: "Charles Darwin", category: "Science", isbn: "978-0-123456-06", copies: 9, available: 7, status: "Available" },
];

const stats = [
  { label: "Total Books", value: "2,450", icon: BookOpen, color: "text-primary" },
  { label: "Issued", value: "340", icon: BookMarked, color: "text-[hsl(var(--warning))]" },
  { label: "Overdue", value: "18", icon: AlertTriangle, color: "text-[hsl(var(--destructive))]" },
  { label: "New Arrivals", value: "24", icon: Clock, color: "text-[hsl(var(--success))]" },
];

export default function Library() {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Library Management</h1>
          <p className="text-muted-foreground text-sm mt-1">Manage books, issues, and returns</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">Issue Book</Button>
          <Button><Plus className="w-4 h-4 mr-2" />Add Book</Button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <CardContent className="p-5 flex items-center gap-4">
              <div className="w-11 h-11 rounded-xl bg-muted flex items-center justify-center">
                <s.icon className={`w-5 h-5 ${s.color}`} />
              </div>
              <div>
                <p className="text-sm text-muted-foreground">{s.label}</p>
                <p className="text-xl font-bold text-foreground">{s.value}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg">Book Catalog</CardTitle>
            <div className="relative w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input placeholder="Search books..." className="pl-9" />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Title</TableHead>
                <TableHead>Author</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Copies</TableHead>
                <TableHead>Available</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {books.map((b) => (
                <TableRow key={b.id}>
                  <TableCell className="font-mono text-xs text-muted-foreground">{b.id}</TableCell>
                  <TableCell className="font-medium text-foreground">{b.title}</TableCell>
                  <TableCell className="text-muted-foreground">{b.author}</TableCell>
                  <TableCell>
                    <Badge variant="secondary">{b.category}</Badge>
                  </TableCell>
                  <TableCell className="text-muted-foreground">{b.copies}</TableCell>
                  <TableCell className="text-muted-foreground">{b.available}</TableCell>
                  <TableCell>
                    <Badge
                      variant={b.status === "Available" ? "default" : "secondary"}
                      className={
                        b.status === "Available"
                          ? "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]"
                          : b.status === "Unavailable"
                          ? "bg-[hsl(var(--destructive))] text-[hsl(var(--destructive-foreground))]"
                          : "bg-[hsl(var(--warning))] text-[hsl(var(--warning-foreground))]"
                      }
                    >
                      {b.status}
                    </Badge>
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
