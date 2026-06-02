import { Card, CardContent } from "@/components/ui/card";
export default function StaffReports() {
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Reports</h1><p className="text-sm text-muted-foreground mt-1">Generate and view operational reports</p></div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {["Daily Operations", "Maintenance Log", "Inventory Report", "Incident Report"].map((r) => (
          <Card key={r}><CardContent className="p-5">
            <h3 className="font-semibold text-foreground mb-2">{r}</h3>
            <p className="text-sm text-muted-foreground mb-3">Last generated: Mar 10, 2026</p>
            <button className="text-sm text-primary font-medium hover:underline">Generate Report</button>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
