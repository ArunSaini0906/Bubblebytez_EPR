import { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { AlertCircle, Bus, Fuel, MapPin, Route, Users } from "lucide-react";
import {
  fetchStudentLocations,
  fetchTransportRoutes,
  optimizeTransport,
  type StudentLocation,
  type TransportOptimization,
  type TransportRoute,
} from "@/lib/api";

export default function Transport() {
  const [routes, setRoutes] = useState<TransportRoute[]>([]);
  const [locations, setLocations] = useState<StudentLocation[]>([]);
  const [optimization, setOptimization] = useState<TransportOptimization | null>(null);
  const [capacity, setCapacity] = useState("40");
  const [loading, setLoading] = useState(true);
  const [optimizing, setOptimizing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    Promise.all([fetchTransportRoutes(), fetchStudentLocations()])
      .then(([routeData, locationData]) => {
        setRoutes(routeData);
        setLocations(locationData);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load transport data"))
      .finally(() => setLoading(false));
  }, []);

  const stats = useMemo(
    () => [
      { label: "Fleet", value: routes.length, icon: Bus, color: "text-primary" },
      { label: "Tracked Students", value: locations.length, icon: Users, color: "text-[hsl(var(--success))]" },
      { label: "Optimized Routes", value: optimization?.routes.length ?? 0, icon: Route, color: "text-[hsl(var(--warning))]" },
      { label: "Projected Cost", value: optimization ? `₹${optimization.total_cost.toFixed(2)}` : "₹0.00", icon: Fuel, color: "text-[hsl(var(--destructive))]" },
    ],
    [locations.length, optimization, routes.length],
  );

  const handleOptimize = async () => {
    setOptimizing(true);
    setError("");
    try {
      const result = await optimizeTransport({ bus_capacity: Number(capacity) || undefined });
      setOptimization(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to optimize routes");
    } finally {
      setOptimizing(false);
    }
  };

  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Transport Management</h1>
          <p className="text-muted-foreground text-sm mt-1">Optimize bus allocation using stored student locations.</p>
        </div>
        <div className="flex items-center gap-2">
          <Input
            value={capacity}
            onChange={(event) => setCapacity(event.target.value)}
            className="w-28"
            inputMode="numeric"
            aria-label="Bus capacity"
          />
          <Button onClick={handleOptimize} disabled={optimizing || loading}>
            <MapPin className="w-4 h-4 mr-2" />
            {optimizing ? "Optimizing" : "Optimize"}
          </Button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((s) => (
          <Card key={s.label}>
            <CardContent className="p-5 flex items-center gap-4">
              <div className="w-11 h-11 rounded-xl bg-muted flex items-center justify-center">
                <s.icon className={`w-5 h-5 ${s.color}`} />
              </div>
              <div>
                <p className="text-sm text-muted-foreground">{s.label}</p>
                <p className="text-xl font-bold text-foreground tabular-nums">{s.value}</p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-lg">Fleet Routes</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Vehicle</TableHead>
                <TableHead>Capacity</TableHead>
                <TableHead>Base Cost</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {routes.map((route) => (
                <TableRow key={route.id}>
                  <TableCell className="font-mono text-sm text-foreground">{route.vehicle}</TableCell>
                  <TableCell className="text-muted-foreground">{route.capacity}</TableCell>
                  <TableCell className="text-muted-foreground">₹{route.cost.toFixed(2)}</TableCell>
                  <TableCell><Badge className="bg-[hsl(var(--success))] text-[hsl(var(--success-foreground))]">Available</Badge></TableCell>
                </TableRow>
              ))}
              {!routes.length && (
                <TableRow>
                  <TableCell colSpan={4} className="text-center py-10 text-sm text-muted-foreground">
                    No transport routes are configured.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {(optimization?.routes ?? []).map((route, index) => (
          <Card key={`${route.route_id ?? "dynamic"}-${index}`}>
            <CardHeader className="pb-3">
              <CardTitle className="text-base flex items-center justify-between">
                <span>{route.vehicle ?? `Dynamic Route ${index + 1}`}</span>
                <span className="text-sm text-muted-foreground">{route.distance.toFixed(2)} km</span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between text-sm">
                <span className="text-muted-foreground">Cost</span>
                <span className="font-semibold text-foreground">₹{route.cost.toFixed(2)}</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {route.assigned_students.map((studentId) => (
                  <Badge key={studentId} variant="secondary">Student #{studentId}</Badge>
                ))}
              </div>
              <div className="space-y-2">
                {route.ordered_stops.map((stop, stopIndex) => (
                  <div key={`${stop.user_id}-${stopIndex}`} className="flex items-center gap-3 text-sm">
                    <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary/10 text-xs font-semibold text-primary">
                      {stopIndex + 1}
                    </span>
                    <span className="text-muted-foreground">
                      {stop.lat.toFixed(4)}, {stop.lng.toFixed(4)}
                    </span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {optimization && !optimization.routes.length && (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            Add student locations through the API before route optimization can produce assignments.
          </CardContent>
        </Card>
      )}
    </motion.div>
  );
}
