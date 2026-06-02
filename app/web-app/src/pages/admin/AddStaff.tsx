import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { toast } from "sonner";
import { createUser } from "@/lib/api";

const departments = ["Science", "Library", "Technology", "Admin", "Operations", "Health", "Security", "Maintenance"];

export default function AddStaff() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", role: "", department: "", phone: "", email: "" });
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name || !form.role) { toast.error("Name and Role are required"); return; }
    setSaving(true);
    try {
      const email = form.email || `${form.name.trim().toLowerCase().replace(/[^a-z0-9]+/g, ".")}@bubblebytez.local`;
      const staff = await createUser({
        name: form.name,
        email,
        role: "STAFF",
        location: form.department || form.role,
      });
      console.info("[Bubblebytez Admin] Staff created", staff);
      toast.success(`Staff "${form.name}" added successfully`);
      navigate("/admin/staff");
    } catch (err) {
      console.error("[Bubblebytez Admin] Staff create failed", err);
      toast.error(err instanceof Error ? err.message : "Unable to add staff");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate(-1)}><ArrowLeft className="w-5 h-5" /></Button>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Add New Staff</h1>
          <p className="text-sm text-muted-foreground mt-0.5">Fill in details to add a new staff member</p>
        </div>
      </div>
      <Card>
        <CardHeader><CardTitle className="text-base">Staff Details</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2"><Label>Full Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Enter full name" /></div>
              <div className="space-y-2"><Label>Role *</Label><Input value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} placeholder="e.g. Lab Assistant" /></div>
              <div className="space-y-2">
                <Label>Department</Label>
                <Select value={form.department} onValueChange={(v) => setForm({ ...form, department: v })}>
                  <SelectTrigger><SelectValue placeholder="Select department" /></SelectTrigger>
                  <SelectContent>{departments.map((d) => <SelectItem key={d} value={d}>{d}</SelectItem>)}</SelectContent>
                </Select>
              </div>
              <div className="space-y-2"><Label>Phone</Label><Input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="+1 555-0200" /></div>
              <div className="space-y-2 md:col-span-2"><Label>Email</Label><Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="email@school.edu" /></div>
            </div>
            <div className="flex gap-3 pt-2">
              <Button type="submit" disabled={saving}>{saving ? "Adding..." : "Add Staff"}</Button>
              <Button type="button" variant="outline" onClick={() => navigate(-1)}>Cancel</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
