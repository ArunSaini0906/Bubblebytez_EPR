import { Card, CardContent } from "@/components/ui/card";
export default function StudentResults() {
  const results = [
    { subject: "Mathematics", grade: "A", marks: "92/100", gpa: "4.0" },
    { subject: "Physics", grade: "A-", marks: "88/100", gpa: "3.7" },
    { subject: "English", grade: "A", marks: "91/100", gpa: "4.0" },
    { subject: "Computer Science", grade: "A+", marks: "97/100", gpa: "4.0" },
    { subject: "History", grade: "B+", marks: "84/100", gpa: "3.3" },
  ];
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Results</h1><p className="text-sm text-muted-foreground mt-1">Academic performance and grades</p></div>
      <div className="space-y-3">
        {results.map((r) => (
          <Card key={r.subject}><CardContent className="p-5 flex items-center justify-between">
            <div><h3 className="font-medium text-foreground">{r.subject}</h3><p className="text-sm text-muted-foreground">Marks: {r.marks}</p></div>
            <div className="text-right"><p className="text-lg font-bold text-primary">{r.grade}</p><p className="text-xs text-muted-foreground">GPA {r.gpa}</p></div>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
