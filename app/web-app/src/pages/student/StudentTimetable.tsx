import { Card, CardContent } from "@/components/ui/card";
export default function StudentTimetable() {
  const days = [
    { day: "Monday", classes: [{ time: "08:00", subject: "Math", room: "R-201" }, { time: "09:00", subject: "Physics", room: "Lab-3" }, { time: "11:00", subject: "English", room: "R-105" }, { time: "13:00", subject: "CS", room: "CS-Lab" }] },
    { day: "Tuesday", classes: [{ time: "08:00", subject: "English", room: "R-105" }, { time: "09:00", subject: "Math", room: "R-201" }, { time: "11:00", subject: "History", room: "R-302" }, { time: "14:00", subject: "Physics", room: "Lab-3" }] },
    { day: "Wednesday", classes: [{ time: "08:00", subject: "Math", room: "R-201" }, { time: "09:00", subject: "CS", room: "CS-Lab" }, { time: "11:00", subject: "Physics", room: "Lab-3" }] },
  ];
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Timetable</h1><p className="text-sm text-muted-foreground mt-1">Weekly class schedule</p></div>
      <div className="space-y-4">
        {days.map((d) => (
          <Card key={d.day}><CardContent className="p-5">
            <h3 className="font-semibold text-foreground mb-3">{d.day}</h3>
            <div className="space-y-2">
              {d.classes.map((c) => (
                <div key={c.time + c.subject} className="flex items-center gap-4 p-2 bg-background rounded-lg">
                  <span className="text-sm font-mono text-muted-foreground w-12">{c.time}</span>
                  <span className="text-sm font-medium text-foreground">{c.subject}</span>
                  <span className="text-xs text-muted-foreground ml-auto">{c.room}</span>
                </div>
              ))}
            </div>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
