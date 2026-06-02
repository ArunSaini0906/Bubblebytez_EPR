import { useEffect, useMemo, useState } from "react";
import { CheckCircle2, Loader2, Save } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  createExam,
  fetchClasses,
  fetchExamMarks,
  fetchExams,
  fetchSectionStudents,
  fetchSections,
  generateReportCards,
  saveExamMarks,
  type ClassInfo,
  type ExamRecord,
  type MarkRecord,
  type SectionInfo,
  type SectionStudentAttendance,
} from "@/lib/api";

const subjectsByClass = {
  primary: ["English", "Hindi", "Mathematics", "EVS", "Computer"],
  middle: ["English", "Hindi", "Mathematics", "Science", "Social Science", "Computer"],
  senior: ["English", "Mathematics", "Physics", "Chemistry", "Computer Science"],
};

function subjectsForClass(className: string) {
  const grade = Number(className);
  if (grade <= 5) return subjectsByClass.primary;
  if (grade <= 10) return subjectsByClass.middle;
  return subjectsByClass.senior;
}

export default function TeacherClasses() {
  const [classes, setClasses] = useState<ClassInfo[]>([]);
  const [sections, setSections] = useState<SectionInfo[]>([]);
  const [students, setStudents] = useState<SectionStudentAttendance[]>([]);
  const [exams, setExams] = useState<ExamRecord[]>([]);
  const [marks, setMarks] = useState<Record<string, number>>({});
  const [selectedClassId, setSelectedClassId] = useState<number | null>(null);
  const [selectedSectionId, setSelectedSectionId] = useState<number | null>(null);
  const [selectedExamId, setSelectedExamId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    fetchClasses()
      .then((rows) => {
        setClasses(rows);
        setSelectedClassId(rows[0]?.id ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load classes"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedClassId) return;
    fetchSections(selectedClassId)
      .then((rows) => {
        setSections(rows);
        setSelectedSectionId(rows[0]?.id ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load sections"));
  }, [selectedClassId]);

  useEffect(() => {
    if (!selectedSectionId) return;
    Promise.all([fetchSectionStudents(selectedSectionId), fetchExams({ section_id: selectedSectionId })])
      .then(([studentRows, examRows]) => {
        setStudents(studentRows);
        setExams(examRows);
        setSelectedExamId(examRows[0]?.id ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load class data"));
  }, [selectedSectionId]);

  useEffect(() => {
    if (!selectedExamId) {
      setMarks({});
      return;
    }
    fetchExamMarks(selectedExamId)
      .then((rows: MarkRecord[]) => {
        const next: Record<string, number> = {};
        rows.forEach((row) => {
          next[`${row.studentId}:${row.subject}`] = row.marksObtained;
        });
        setMarks(next);
      })
      .catch(() => setMarks({}));
  }, [selectedExamId]);

  const selectedClass = classes.find((item) => item.id === selectedClassId);
  const subjects = useMemo(() => subjectsForClass(selectedClass?.name || "1"), [selectedClass?.name]);

  const ensureExam = async () => {
    if (selectedExamId) return selectedExamId;
    if (!selectedSectionId) throw new Error("Select a section first");
    const exam = await createExam({
      sectionId: selectedSectionId,
      name: "Teacher Assessment",
      term: "teacher-entry",
      academicYear: "2026-27",
      examDate: new Date().toISOString().slice(0, 10),
      maxMarks: 100,
    });
    setSelectedExamId(exam.id);
    setExams((current) => [{ id: exam.id, schoolId: exam.schoolId, sectionId: exam.sectionId, name: exam.name, term: exam.term, maxMarks: 100, status: "draft" }, ...current]);
    return exam.id;
  };

  const saveMarks = async () => {
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const examId = await ensureExam();
      const payload = students.flatMap((student) =>
        subjects.map((subject) => ({
          studentId: student.studentId,
          subject,
          marksObtained: Number(marks[`${student.studentId}:${subject}`] ?? 0),
          maxMarks: 100,
        })),
      );
      const saved = await saveExamMarks(examId, payload);
      const generated = await generateReportCards(examId);
      setMessage(`Saved ${saved.saved} marks and generated ${generated.generated} parent report cards.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save marks");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">My Classes</h1>
        <p className="mt-1 text-sm text-muted-foreground">Select a section, add subject-wise marks, and publish parent report cards.</p>
      </div>

      {loading && (
        <Card>
          <CardContent className="p-8 text-center text-sm text-muted-foreground">
            <Loader2 className="mx-auto mb-3 h-5 w-5 animate-spin" />
            Loading classes...
          </CardContent>
        </Card>
      )}

      {error && <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm text-destructive">{error}</div>}
      {message && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-700">
          <CheckCircle2 className="h-4 w-4" />
          {message}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[260px_1fr]">
        <aside className="space-y-3">
          {classes.map((classItem) => (
            <button
              key={classItem.id}
              type="button"
              onClick={() => setSelectedClassId(classItem.id)}
              className={`w-full rounded-lg border p-4 text-left transition-colors ${
                selectedClassId === classItem.id ? "border-primary bg-primary/5" : "border-border bg-card hover:border-primary/40"
              }`}
            >
              <p className="font-semibold text-foreground">Class {classItem.name}</p>
              <p className="mt-1 text-sm text-muted-foreground">{classItem.totalStudents} students</p>
            </button>
          ))}
        </aside>

        <section className="min-w-0 space-y-4">
          <Card>
            <CardContent className="flex flex-wrap items-center gap-3 p-4">
              {sections.map((section) => (
                <Button
                  key={section.id}
                  type="button"
                  variant={selectedSectionId === section.id ? "default" : "outline"}
                  onClick={() => setSelectedSectionId(section.id)}
                >
                  Section {section.name}
                </Button>
              ))}
              <select
                className="h-10 rounded-md border border-input bg-background px-3 text-sm"
                value={selectedExamId ?? ""}
                onChange={(event) => setSelectedExamId(event.target.value ? Number(event.target.value) : null)}
              >
                <option value="">New Teacher Assessment</option>
                {exams.map((exam) => (
                  <option key={exam.id} value={exam.id}>
                    {exam.name} ({exam.term})
                  </option>
                ))}
              </select>
              <Button type="button" onClick={saveMarks} disabled={saving || students.length === 0}>
                {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
                Save Marks
              </Button>
            </CardContent>
          </Card>

          <div className="overflow-x-auto rounded-lg border border-border bg-card">
            <table className="w-full min-w-[980px] text-sm">
              <thead className="bg-muted/50 text-left text-xs uppercase text-muted-foreground">
                <tr>
                  <th className="px-4 py-3 font-medium">Student</th>
                  {subjects.map((subject) => (
                    <th key={subject} className="px-4 py-3 font-medium">{subject}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {students.slice(0, 60).map((student) => (
                  <tr key={student.studentId}>
                    <td className="px-4 py-3 font-medium text-foreground">{student.studentName}</td>
                    {subjects.map((subject) => {
                      const key = `${student.studentId}:${subject}`;
                      return (
                        <td key={subject} className="px-4 py-3">
                          <Input
                            type="number"
                            min={0}
                            max={100}
                            value={marks[key] ?? ""}
                            onChange={(event) => setMarks((current) => ({ ...current, [key]: Number(event.target.value) }))}
                            className="w-20"
                          />
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {students.length > 60 && (
            <p className="text-xs text-muted-foreground">Showing first 60 students for fast entry. Use smaller sections or filters for full-batch entry.</p>
          )}
        </section>
      </div>
    </div>
  );
}
