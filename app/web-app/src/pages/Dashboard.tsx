import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Users,
  GraduationCap,
  BookOpen,
  Route,
  TrendingUp,
  AlertCircle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchDashboard, openRealtimeSocket, type DashboardPayload } from "@/lib/api";

const ease = "easeOut" as const;

export default function Dashboard() {
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [liveStatus, setLiveStatus] = useState<"connected" | "closed" | "error">("closed");
  const [lastUpdated, setLastUpdated] = useState<string>("");

  useEffect(() => {
    setLoading(true);
    fetchDashboard()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load dashboard"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const socket = openRealtimeSocket<DashboardPayload>(
      ["analytics", "attendance", "fee_status"],
      (message) => {
        if (message.event === "dashboard.snapshot") {
          setData(message.payload);
          setLastUpdated(new Date().toLocaleTimeString());
        }
        if (message.event === "fee.status_updated" || message.event === "attendance.updated") {
          fetchDashboard().then(setData).catch(() => undefined);
        }
      },
      { onStatus: setLiveStatus },
    );
    return () => socket?.close();
  }, []);

  const metrics = [
    ...(data?.scope === "global"
      ? [{ label: "Schools", value: data?.metrics.total_schools ?? 0, icon: GraduationCap }]
      : []),
    { label: "Students", value: data?.metrics.total_students ?? 0, icon: Users },
    { label: "Teachers", value: data?.metrics.active_teachers ?? 0, icon: GraduationCap },
    { label: data?.scope === "global" ? "Staff" : "Courses", value: data?.scope === "global" ? data?.metrics.active_staff ?? 0 : data?.metrics.total_courses ?? 0, icon: BookOpen },
    { label: "Routes", value: data?.metrics.active_routes ?? 0, icon: Route },
  ].slice(0, 4);

  return (
    <div className="space-y-8">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-foreground text-balance">
              Overview
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              {data?.scope === "global" ? "Platform-wide ERP metrics across all institutes." : "Live institutional metrics from the FastAPI backend."}
            </p>
          </div>
          <div className="flex items-center gap-2 rounded-md border border-border px-3 py-2 text-xs text-muted-foreground">
            <span className={`h-2 w-2 rounded-full ${liveStatus === "connected" ? "bg-emerald-500" : liveStatus === "error" ? "bg-red-500" : "bg-amber-500"}`} />
            {liveStatus === "connected" ? "Live" : "Reconnecting"}{lastUpdated ? ` - ${lastUpdated}` : ""}
          </div>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {metrics.map((metric, i) => (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.4, ease }}
            key={metric.label}
            className="bg-card p-5 rounded-xl shadow-card"
          >
            <div className="flex justify-between items-start mb-4">
              <div className="p-2 bg-background rounded-lg">
                <metric.icon className="w-5 h-5 text-primary" />
              </div>
              {loading && <span className="text-xs text-muted-foreground">Loading</span>}
            </div>
            <span className="text-sm text-muted-foreground mb-1 block">{metric.label}</span>
            <span className="text-2xl font-semibold tracking-tight tabular-nums text-foreground">
              {metric.value.toLocaleString()}
            </span>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, duration: 0.4, ease }}
          className="lg:col-span-2 bg-card rounded-xl shadow-card p-6"
        >
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-base font-semibold text-foreground">Course Completion</h2>
              <p className="text-xs text-muted-foreground mt-0.5">Average progress by course</p>
            </div>
            <div className="p-1.5 bg-success/10 rounded-lg">
              <TrendingUp className="w-4 h-4 text-success" />
            </div>
          </div>
          {data?.course_progress.length ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data.course_progress}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                <XAxis dataKey="course" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }} />
                <YAxis domain={[0, 100]} axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }} tickFormatter={(v) => `${v}%`} />
                <Tooltip />
                <Bar dataKey="completion" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} name="Completion %" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[280px] flex items-center justify-center text-sm text-muted-foreground">
              No course progress has been recorded yet.
            </div>
          )}
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25, duration: 0.4, ease }}
          className="bg-card rounded-xl shadow-card p-6"
        >
          <h2 className="text-base font-semibold text-foreground mb-6">User Roles</h2>
          {data?.role_distribution.length ? (
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data.role_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                <XAxis dataKey="role" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }} />
                <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }} />
                <Tooltip />
                <Bar dataKey="count" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[280px] flex items-center justify-center text-sm text-muted-foreground">
              No users found.
            </div>
          )}
        </motion.div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { label: "Enrollments", value: data?.metrics.total_enrollments ?? 0 },
          { label: "Avg. Completion", value: `${data?.metrics.average_completion ?? 0}%` },
          { label: "Optimized Distance", value: `${data?.metrics.optimized_distance ?? 0} km` },
        ].map((item) => (
          <div key={item.label} className="bg-card rounded-xl shadow-card p-5">
            <p className="text-sm text-muted-foreground">{item.label}</p>
            <p className="text-2xl font-semibold text-foreground mt-1 tabular-nums">{item.value}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
