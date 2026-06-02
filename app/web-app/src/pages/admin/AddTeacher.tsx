import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";
import { createUser } from "@/lib/api";

export default function AddTeacher() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", phone: "", subject: "", qualification: "" });
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name || !form.subject) { toast.error("Name and Subject are required"); return; }
    setSaving(true);
    try {
      const email = form.email || `${form.name.trim().toLowerCase().replace(/[^a-z0-9]+/g, ".")}@bubblebytez.local`;
      const teacher = await createUser({
        name: form.name,
        email,
        role: "TEACHER",
        location: form.subject,
      });
      console.info("[Bubblebytez Admin] Teacher created", teacher);
      toast.success(`Teacher "${form.name}" added successfully`);
      navigate("/admin/teachers");
    } catch (err) {
      console.error("[Bubblebytez Admin] Teacher create failed", err);
      toast.error(err instanceof Error ? err.message : "Unable to add teacher");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate(-1)}><ArrowLeft className="w-5 h-5" /></Button>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Add New Teacher</h1>
          <p className="text-sm text-muted-foreground mt-0.5">Fill in details to add a new faculty member</p>
        </div>
      </div>
      <Card>
        <CardHeader><CardTitle className="text-base">Teacher Details</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2"><Label>Full Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Enter full name" /></div>
              <div className="space-y-2"><Label>Subject *</Label><Input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} placeholder="e.g. Mathematics" /></div>
              <div className="space-y-2"><Label>Email</Label><Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="email@school.edu" /></div>
              <div className="space-y-2"><Label>Phone</Label><Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="+1 555-0100" /></div>
              <div className="space-y-2 md:col-span-2"><Label>Qualification</Label><Input value={form.qualification} onChange={(e) => setForm({ ...form, qualification: e.target.value })} placeholder="e.g. Ph.D. in Mathematics" /></div>
            </div>
            <div className="flex gap-3 pt-2">
              <Button type="submit" disabled={saving}>{saving ? "Adding..." : "Add Teacher"}</Button>
              <Button type="button" variant="outline" onClick={() => navigate(-1)}>Cancel</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
