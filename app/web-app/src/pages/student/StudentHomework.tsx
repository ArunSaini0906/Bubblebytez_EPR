import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
export default function StudentHomework() {
  const homework = [
    { subject: "Mathematics", title: "Algebra Problems Ch.5", due: "Mar 18", status: "Pending" },
    { subject: "Physics", title: "Newton's Laws Worksheet", due: "Mar 17", status: "Submitted" },
    { subject: "English", title: "Essay: Modern Literature", due: "Mar 20", status: "Pending" },
    { subject: "Computer Science", title: "Python Assignment 4", due: "Mar 15", status: "Graded" },
  ];
  const sc: Record<string, string> = { Pending: "bg-[hsl(var(--warning))] text-[hsl(var(--warning-foreground))]", Submitted: "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]", Graded: "bg-primary text-primary-foreground" };
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Homework</h1><p className="text-sm text-muted-foreground mt-1">Pending and submitted assignments</p></div>
      <div className="space-y-3">
        {homework.map((h) => (
          <Card key={h.title}><CardContent className="p-5 flex items-center justify-between">
            <div><h3 className="font-medium text-foreground">{h.title}</h3><p className="text-sm text-muted-foreground">{h.subject} · Due {h.due}</p></div>
            <Badge className={sc[h.status]}>{h.status}</Badge>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
