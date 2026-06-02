import { Card, CardContent } from "@/components/ui/card";
export default function TeacherAttendance() {
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Attendance</h1><p className="text-sm text-muted-foreground mt-1">Mark and review class attendance</p></div>
      <Card><CardContent className="p-6">
        <div className="text-center py-12"><p className="text-muted-foreground">Select a class to mark attendance</p>
          <div className="flex flex-wrap justify-center gap-2 mt-4">
            {["10-A", "10-B", "11-A", "12-A", "11-B"].map((c) => (
              <button key={c} className="px-4 py-2 bg-primary/10 text-primary rounded-lg text-sm font-medium hover:bg-primary/20 transition-colors">{c}</button>
            ))}
          </div>
        </div>
      </CardContent></Card>
    </div>
  );
}
