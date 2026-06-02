import { Card, CardContent } from "@/components/ui/card";
import { Bell } from "lucide-react";
export default function ParentNotifications() {
  const notifications = [
    { title: "Parent-Teacher Meeting", message: "Scheduled for March 15, 2026 at 10:00 AM", time: "2 hours ago", type: "event" },
    { title: "Fee Payment Reminder", message: "Transport fee of ₹800 is overdue", time: "1 day ago", type: "alert" },
    { title: "Mid-Term Exam Schedule", message: "Exams start from March 20, 2026", time: "2 days ago", type: "info" },
    { title: "Homework Submitted", message: "Alex submitted Physics worksheet", time: "3 days ago", type: "info" },
  ];
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Notifications</h1><p className="text-sm text-muted-foreground mt-1">Important updates and alerts</p></div>
      <div className="space-y-3">
        {notifications.map((n) => (
          <Card key={n.title}><CardContent className="p-5">
            <div className="flex items-start gap-3">
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${n.type === "alert" ? "bg-destructive/10" : n.type === "event" ? "bg-primary/10" : "bg-muted"}`}>
                <Bell className={`w-4 h-4 ${n.type === "alert" ? "text-destructive" : n.type === "event" ? "text-primary" : "text-muted-foreground"}`} />
              </div>
              <div>
                <h3 className="font-medium text-foreground">{n.title}</h3>
                <p className="text-sm text-muted-foreground mt-1">{n.message}</p>
                <p className="text-xs text-muted-foreground/70 mt-2">{n.time}</p>
              </div>
            </div>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
