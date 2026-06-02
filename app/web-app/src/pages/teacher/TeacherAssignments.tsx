import { useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter, DialogDescription } from "@/components/ui/dialog";
import { Plus, Upload, FileText, X, Calendar, BookOpen } from "lucide-react";
import { toast } from "sonner";

interface Assignment {
  id: string;
  title: string;
  class: string;
  due: string;
  submissions: string;
  status: "Active" | "Completed";
  description?: string;
  fileName?: string;
}

const initialAssignments: Assignment[] = [
  { id: "1", title: "Algebra Chapter 5 Problems", class: "10-A", due: "Mar 18", submissions: "28/32", status: "Active" },
  { id: "2", title: "Trigonometry Worksheet", class: "10-B", due: "Mar 20", submissions: "12/30", status: "Active" },
  { id: "3", title: "Calculus Mid-Term Prep", class: "11-A", due: "Mar 15", submissions: "28/28", status: "Completed" },
];

export default function TeacherAssignments() {
  const [assignments, setAssignments] = useState<Assignment[]>(initialAssignments);
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [cls, setCls] = useState("");
  const [due, setDue] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState<File | null>(null);

  const resetForm = () => {
    setTitle("");
    setCls("");
    setDue("");
    setDescription("");
    setFile(null);
  };

  const handleSubmit = () => {
    if (!title.trim() || !cls || !due) {
      toast.error("Please fill in title, class, and due date");
      return;
    }
    const newAssignment: Assignment = {
      id: Date.now().toString(),
      title: title.trim(),
      class: cls,
      due: new Date(due).toLocaleDateString("en-US", { month: "short", day: "numeric" }),
      submissions: "0/32",
      status: "Active",
      description,
      fileName: file?.name,
    };
    setAssignments((prev) => [newAssignment, ...prev]);
    toast.success("Assignment created successfully");
    resetForm();
    setOpen(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Assignments</h1>
          <p className="text-sm text-muted-foreground mt-1">Create and manage assignments</p>
        </div>
        <Dialog open={open} onOpenChange={(v) => { setOpen(v); if (!v) resetForm(); }}>
          <DialogTrigger asChild>
            <Button><Plus className="h-4 w-4 mr-2" />New Assignment</Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-lg">
            <DialogHeader>
              <DialogTitle>Create New Assignment</DialogTitle>
              <DialogDescription>Fill in the details and optionally upload a file.</DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-2">
              <div className="space-y-2">
                <Label htmlFor="title">Title</Label>
                <Input id="title" placeholder="e.g. Chapter 6 Exercises" value={title} onChange={(e) => setTitle(e.target.value)} />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Class</Label>
                  <Select value={cls} onValueChange={setCls}>
                    <SelectTrigger><SelectValue placeholder="Select class" /></SelectTrigger>
                    <SelectContent>
                      {["9-A","9-B","9-C","10-A","10-B","10-C","11-A","11-B","12-A","12-B"].map((c) => (
                        <SelectItem key={c} value={c}>{c}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="due">Due Date</Label>
                  <Input id="due" type="date" value={due} onChange={(e) => setDue(e.target.value)} />
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="desc">Description (optional)</Label>
                <Textarea id="desc" placeholder="Instructions for the assignment..." rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
              </div>
              <div className="space-y-2">
                <Label>Upload File (optional)</Label>
                {file ? (
                  <div className="flex items-center gap-3 rounded-md border border-border bg-muted/50 p-3">
                    <FileText className="h-5 w-5 text-primary shrink-0" />
                    <span className="text-sm text-foreground truncate flex-1">{file.name}</span>
                    <span className="text-xs text-muted-foreground shrink-0">{(file.size / 1024).toFixed(0)} KB</span>
                    <button onClick={() => setFile(null)} className="text-muted-foreground hover:text-destructive"><X className="h-4 w-4" /></button>
                  </div>
                ) : (
                  <label className="flex flex-col items-center justify-center gap-2 rounded-md border-2 border-dashed border-border p-6 cursor-pointer hover:border-primary/50 hover:bg-muted/30 transition-colors">
                    <Upload className="h-8 w-8 text-muted-foreground" />
                    <span className="text-sm text-muted-foreground">Click to upload PDF, DOC, or image</span>
                    <input type="file" className="hidden" accept=".pdf,.doc,.docx,.png,.jpg,.jpeg" onChange={(e) => { if (e.target.files?.[0]) setFile(e.target.files[0]); }} />
                  </label>
                )}
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => { resetForm(); setOpen(false); }}>Cancel</Button>
              <Button onClick={handleSubmit}>Create Assignment</Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      <div className="space-y-3">
        {assignments.map((a) => (
          <Card key={a.id}>
            <CardContent className="p-5 flex items-center justify-between gap-4">
              <div className="flex items-start gap-3 min-w-0">
                <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center shrink-0">
                  {a.fileName ? <FileText className="h-5 w-5 text-primary" /> : <BookOpen className="h-5 w-5 text-primary" />}
                </div>
                <div className="min-w-0">
                  <h3 className="font-medium text-foreground">{a.title}</h3>
                  <div className="flex items-center gap-2 text-sm text-muted-foreground mt-1 flex-wrap">
                    <span>Class {a.class}</span>
                    <span>·</span>
                    <span className="flex items-center gap-1"><Calendar className="h-3 w-3" />Due {a.due}</span>
                    <span>·</span>
                    <span>{a.submissions} submitted</span>
                    {a.fileName && (<><span>·</span><span className="flex items-center gap-1"><FileText className="h-3 w-3" />{a.fileName}</span></>)}
                  </div>
                </div>
              </div>
              <Badge className={a.status === "Active" ? "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]" : ""}>{a.status}</Badge>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
