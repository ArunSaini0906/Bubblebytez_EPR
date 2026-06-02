import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
export default function StaffLogistics() {
  const items = [
    { name: "Classroom Supplies Order", status: "In Transit", date: "Mar 12" },
    { name: "Lab Equipment Delivery", status: "Received", date: "Mar 10" },
    { name: "Cafeteria Restock", status: "Pending", date: "Mar 15" },
    { name: "Office Furniture", status: "In Transit", date: "Mar 14" },
  ];
  const sc: Record<string, string> = { "In Transit": "bg-[hsl(var(--warning))] text-[hsl(var(--warning-foreground))]", Received: "bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]", Pending: "bg-muted text-muted-foreground" };
  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold text-foreground">Logistics</h1><p className="text-sm text-muted-foreground mt-1">Manage supplies and deliveries</p></div>
      <div className="space-y-3">
        {items.map((i) => (
          <Card key={i.name}><CardContent className="p-5 flex items-center justify-between">
            <div><h3 className="font-medium text-foreground">{i.name}</h3><p className="text-sm text-muted-foreground">Expected: {i.date}</p></div>
            <Badge className={sc[i.status]}>{i.status}</Badge>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
