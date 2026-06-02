import { Card, CardContent } from "@/components/ui/card";
export default function StudentExams() {
  const exams = [
    { subject: "Mathematics", date: "Mar 20", time: "09:00 - 12:00", room: "Hall-A" },
    { subject: "Physics", date: "Mar 22", time: "09:00 - 12:00", room: "Hall-B" },
    { subject: "English", date: "Mar 24", time: "09:00 - 11:30", room: "Hall-A" },
    { subject: "Computer Science", date: "Mar 26", time: "14:00 - 17:00", room: "CS-Lab" },
  ];
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Exams</h1><p className="text-sm text-muted-foreground mt-1">Upcoming examination schedule</p></div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {exams.map((e) => (
          <Card key={e.subject}><CardContent className="p-5">
            <h3 className="font-semibold text-foreground mb-2">{e.subject}</h3>
            <div className="text-sm text-muted-foreground space-y-1"><p>{e.date}</p><p className="font-mono text-xs">{e.time}</p><p>Room: {e.room}</p></div>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
