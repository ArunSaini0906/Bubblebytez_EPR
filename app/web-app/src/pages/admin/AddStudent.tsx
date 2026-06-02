import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { toast } from "sonner";
import { createStudent, fetchClasses, fetchSections, type SectionInfo } from "@/lib/api";
import type { ClassInfo } from "@/data/schoolData";

const bloodGroups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];

export default function AddStudent() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", phone: "", classId: "", sectionId: "", bloodGroup: "", gender: "", dob: "", parentName: "", parentPhone: "", address: "" });
  const [classes, setClasses] = useState<ClassInfo[]>([]);
  const [sections, setSections] = useState<SectionInfo[]>([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchClasses()
      .then(setClasses)
      .catch((err) => toast.error(err instanceof Error ? err.message : "Unable to load classes"));
  }, []);

  useEffect(() => {
    if (!form.classId) {
      setSections([]);
      return;
    }
    fetchSections(Number(form.classId))
      .then(setSections)
      .catch((err) => toast.error(err instanceof Error ? err.message : "Unable to load sections"));
  }, [form.classId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.name || !form.sectionId || !form.bloodGroup) { toast.error("Name, section, and blood group are required"); return; }
    setSaving(true);
    try {
      const student = await createStudent({
        name: form.name,
        email: form.email,
        phone: form.phone,
        sectionId: Number(form.sectionId),
        bloodGroup: form.bloodGroup,
        gender: form.gender as "Male" | "Female",
        dob: form.dob,
        parentName: form.parentName,
        parentPhone: form.parentPhone,
        address: form.address,
      });
      console.info("[Bubblebytez Admin] Student created", student);
      toast.success(`Student "${form.name}" added`);
      navigate("/admin/students");
    } catch (err) {
      console.error("[Bubblebytez Admin] Student create failed", err);
      toast.error(err instanceof Error ? err.message : "Unable to add student");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate(-1)}><ArrowLeft className="w-5 h-5" /></Button>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Add New Student</h1>
          <p className="text-sm text-muted-foreground mt-0.5">Fill in details to enroll a new student</p>
        </div>
      </div>
      <Card>
        <CardHeader><CardTitle className="text-base">Student Details</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2"><Label>Full Name *</Label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Enter full name" /></div>
              <div className="space-y-2">
                <Label>Class *</Label>
                <Select value={form.classId} onValueChange={(v) => setForm({ ...form, classId: v, sectionId: "" })}>
                  <SelectTrigger><SelectValue placeholder="Select class" /></SelectTrigger>
                  <SelectContent>
                    {classes.map((classRow) => <SelectItem key={classRow.id ?? classRow.name} value={String(classRow.id)}>{classRow.name}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Section *</Label>
                <Select value={form.sectionId} onValueChange={(v) => setForm({ ...form, sectionId: v })} disabled={!form.classId}>
                  <SelectTrigger><SelectValue placeholder="Select section" /></SelectTrigger>
                  <SelectContent>
                    {sections.map((section) => <SelectItem key={section.id} value={String(section.id)}>{section.name}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Gender</Label>
                <Select value={form.gender} onValueChange={(v) => setForm({ ...form, gender: v })}>
                  <SelectTrigger><SelectValue placeholder="Select gender" /></SelectTrigger>
                  <SelectContent><SelectItem value="Male">Male</SelectItem><SelectItem value="Female">Female</SelectItem></SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Blood Group *</Label>
                <Select value={form.bloodGroup} onValueChange={(v) => setForm({ ...form, bloodGroup: v })}>
                  <SelectTrigger><SelectValue placeholder="Select blood group" /></SelectTrigger>
                  <SelectContent>
                    {bloodGroups.map((group) => <SelectItem key={group} value={group}>{group}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2"><Label>Date of Birth</Label><Input type="date" value={form.dob} onChange={(e) => setForm({ ...form, dob: e.target.value })} /></div>
              <div className="space-y-2"><Label>Parent Name</Label><Input value={form.parentName} onChange={(e) => setForm({ ...form, parentName: e.target.value })} placeholder="Parent/Guardian name" /></div>
              <div className="space-y-2"><Label>Parent Phone</Label><Input value={form.parentPhone} onChange={(e) => setForm({ ...form, parentPhone: e.target.value })} placeholder="+91 98765 43210" /></div>
              <div className="space-y-2 md:col-span-2"><Label>Address</Label><Input value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} placeholder="Full address" /></div>
            </div>
            <div className="flex gap-3 pt-2">
              <Button type="submit" disabled={saving}>{saving ? "Adding..." : "Add Student"}</Button>
              <Button type="button" variant="outline" onClick={() => navigate(-1)}>Cancel</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
