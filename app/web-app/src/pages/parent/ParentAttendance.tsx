import { Card, CardContent } from "@/components/ui/card";
export default function ParentAttendance() {
  const months = [
    { month: "March 2026", present: 18, absent: 1, total: 19 },
    { month: "February 2026", present: 20, absent: 2, total: 22 },
    { month: "January 2026", present: 19, absent: 1, total: 20 },
  ];
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Child Attendance</h1><p className="text-sm text-muted-foreground mt-1">Monthly attendance records for Alex Thompson</p></div>
      <div className="space-y-3">
        {months.map((m) => (
          <Card key={m.month}><CardContent className="p-5 flex items-center justify-between">
            <div><h3 className="font-medium text-foreground">{m.month}</h3><p className="text-sm text-muted-foreground">{m.present} present · {m.absent} absent</p></div>
            <span className="text-lg font-semibold tabular-nums text-foreground">{((m.present / m.total) * 100).toFixed(1)}%</span>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
