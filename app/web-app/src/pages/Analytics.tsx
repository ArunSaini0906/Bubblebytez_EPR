import { useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { Activity, BarChart3, Download, GraduationCap, Route, Users } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { fetchOperationalAnalytics, fetchPlatformAnalytics, openRealtimeSocket } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

type AnalyticsPayload = {
  kpis?: Record<string, number>;
  charts?: Record<string, Array<Record<string, number | string>>>;
  academicAnalytics?: Record<string, Array<Record<string, number | string>>>;
  transportAnalytics?: Record<string, Array<Record<string, number | string>> | Record<string, number>>;
  libraryAnalytics?: Record<string, Array<Record<string, number | string>>>;
  systemAnalytics?: Record<string, Array<Record<string, number | string>>>;
};

const colors = ["#2563eb", "#16a34a", "#f59e0b", "#dc2626", "#7c3aed", "#0891b2"];

function ChartPanel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-lg bg-card p-5 shadow-card">
      <h2 className="mb-4 text-sm font-semibold text-foreground">{title}</h2>
      <div className="h-72">{children}</div>
    </div>
  );
}

export default function Analytics() {
  const user = useAuthStore((state) => state.user);
  const isPlatform = user?.role === "SUPER_ADMIN";
  const [data, setData] = useState<AnalyticsPayload | null>(null);
  const [error, setError] = useState("");
  const [liveStatus, setLiveStatus] = useState<"connected" | "closed" | "error">("closed");

  const loadAnalytics = () => {
    const request = isPlatform ? fetchPlatformAnalytics() : fetchOperationalAnalytics();
    request
      .then((payload) => setData(payload as AnalyticsPayload))
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load analytics"));
  };

  useEffect(() => {
    loadAnalytics();
  }, [isPlatform]);

  useEffect(() => {
    const socket = openRealtimeSocket(["analytics", "attendance", "fee_status"], (message) => {
      if (["dashboard.snapshot", "attendance.updated", "fee.status_updated", "transport.optimized"].includes(message.event)) {
        loadAnalytics();
      }
    }, { onStatus: setLiveStatus });
    return () => socket?.close();
  }, [isPlatform]);

  const charts = data?.charts || {};
  const academic = data?.academicAnalytics || {};
  const transport = data?.transportAnalytics || {};
  const library = data?.libraryAnalytics || {};
  const system = data?.systemAnalytics || {};

  const stats = useMemo(() => {
    if (isPlatform) {
      return [
        { label: "Institutes", value: data?.kpis?.totalInstitutes ?? 0, icon: GraduationCap },
        { label: "Students", value: data?.kpis?.totalActiveStudents ?? 0, icon: Users },
        { label: "Teachers", value: data?.kpis?.totalTeachers ?? 0, icon: BarChart3 },
        { label: "Active Users", value: data?.kpis?.activeUsers ?? 0, icon: Activity },
      ];
    }
    return [
      { label: "Class Attendance", value: academic.classWiseAttendanceHistogram?.length ?? 0, icon: BarChart3 },
      { label: "Subjects", value: academic.subjectPerformanceCharts?.length ?? 0, icon: GraduationCap },
      { label: "Routes", value: (transport.busOccupancyChart as Array<unknown> | undefined)?.length ?? 0, icon: Route },
      { label: "Active Roles", value: system.activeUsers?.length ?? 0, icon: Users },
    ];
  }, [academic, data, isPlatform, system, transport]);

  const pieData = isPlatform
    ? charts.studentDistributionPieChart || []
    : academic.examPerformanceAnalytics || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Analytics</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {isPlatform ? "Institution-level platform analytics with aggregate finance separated by institute." : "Real-time operational intelligence for this institute."}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-2 rounded-md border border-border px-3 py-2 text-xs text-muted-foreground">
            <span className={`h-2 w-2 rounded-full ${liveStatus === "connected" ? "bg-emerald-500" : "bg-amber-500"}`} />
            {liveStatus === "connected" ? "Live" : "Connecting"}
          </span>
          <button className="flex items-center gap-2 rounded-md bg-card px-4 py-2.5 text-sm font-medium text-foreground shadow-card">
            <Download className="w-4 h-4" /> Export
          </button>
        </div>
      </div>

      {error && <div className="rounded-md bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</div>}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="rounded-lg bg-card p-5 shadow-card">
            <div className="mb-3 w-fit rounded-md bg-background p-2">
              <stat.icon className="h-4 w-4 text-muted-foreground" />
            </div>
            <span className="text-sm text-muted-foreground">{stat.label}</span>
            <p className="mt-1 text-2xl font-semibold tabular-nums text-foreground">{Number(stat.value).toLocaleString()}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <ChartPanel title={isPlatform ? "Institute-wise Students" : "Class-wise Attendance"}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={isPlatform ? charts.instituteWiseTotalStudentsHistogram : academic.classWiseAttendanceHistogram}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey={isPlatform ? "name" : "class"} tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Bar dataKey={isPlatform ? "students" : "attendancePercent"} fill="#2563eb" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title={isPlatform ? "Growth Trend" : "Daily Attendance"}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={isPlatform ? charts.instituteGrowthLineChart : academic.dailyAttendanceLineChart}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey={isPlatform ? "institutes" : "present"} stroke="#16a34a" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title={isPlatform ? "Student Distribution" : "Exam Performance"}>
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={pieData} dataKey={isPlatform ? "value" : "students"} nameKey={isPlatform ? "name" : "grade"} innerRadius={55} outerRadius={92}>
                {pieData.map((_, index) => (
                  <Cell key={index} fill={colors[index % colors.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title={isPlatform ? "Daily Active Users" : "Subject Performance"}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={isPlatform ? charts.dailyActiveUsersGraph : academic.subjectPerformanceCharts}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey={isPlatform ? "date" : "subject"} tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Area type="monotone" dataKey={isPlatform ? "activeUsers" : "averagePercentage"} stroke="#0891b2" fill="#0891b2" fillOpacity={0.18} />
            </AreaChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title={isPlatform ? "Real-time Attendance Overview" : "Transport Occupancy"}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={isPlatform ? charts.realTimeAttendanceOverview : (transport.busOccupancyChart as Array<Record<string, number | string>>)}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey={isPlatform ? "status" : "vehicle"} tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Bar dataKey={isPlatform ? "count" : "occupancyPercent"} fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title={isPlatform ? "Role Usage" : "Library Activity"}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={isPlatform ? charts.activeUserRolesChart : library.mostIssuedBooks}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey={isPlatform ? "role" : "title"} tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Bar dataKey={isPlatform ? "count" : "issues"} fill="#7c3aed" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartPanel>
      </div>
    </div>
  );
}
