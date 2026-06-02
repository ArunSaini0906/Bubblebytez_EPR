import { useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  AlertCircle,
  BarChart3,
  Building2,
  Cpu,
  GraduationCap,
  Landmark,
  Loader2,
  PackageCheck,
  Radio,
  ReceiptIndianRupee,
  ShieldCheck,
  Users,
  WalletCards,
} from "lucide-react";
import {
  fetchAssetAnalytics,
  fetchAssets,
  fetchFinanceAnalytics,
  fetchInstitutePortal,
  fetchPlatformAnalytics,
  fetchRealtimeEvents,
  fetchSchools,
  openRealtimeSocket,
  type InstitutePortalPayload,
  type RealtimeMessage,
  type SchoolRecord,
} from "@/lib/api";

type PortalTab = "overview" | "institutes" | "finance" | "assets";
type ChartRow = Record<string, string | number | null | undefined>;

const chartColors = ["#2563eb", "#059669", "#f59e0b", "#e11d48", "#7c3aed", "#0891b2"];

function asObject(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : {};
}

function asArray(value: unknown): ChartRow[] {
  return Array.isArray(value) ? (value as ChartRow[]) : [];
}

function num(value: unknown) {
  return typeof value === "number" ? value : Number(value || 0);
}

function currency(value: unknown) {
  return `Rs ${num(value).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

function labelize(value?: string | null) {
  return (value || "active").replace(/[_-]+/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatUptime(seconds: unknown) {
  const value = num(seconds);
  if (!value) return "Live";
  const hours = Math.floor(value / 3600);
  const minutes = Math.floor((value % 3600) / 60);
  return `${hours}h ${minutes}m`;
}

function MetricCard({
  label,
  value,
  icon: Icon,
  tone = "blue",
}: {
  label: string;
  value: string | number;
  icon: typeof Building2;
  tone?: "blue" | "green" | "amber" | "rose";
}) {
  const tones = {
    blue: "bg-blue-500/10 text-blue-600",
    green: "bg-emerald-500/10 text-emerald-600",
    amber: "bg-amber-500/10 text-amber-600",
    rose: "bg-rose-500/10 text-rose-600",
  };
  return (
    <div className="rounded-lg border border-border bg-card p-4 shadow-card">
      <div className="mb-4 flex items-center justify-between">
        <span className={`rounded-md p-2 ${tones[tone]}`}>
          <Icon className="h-5 w-5" />
        </span>
      </div>
      <p className="text-xs font-medium uppercase text-muted-foreground">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums text-foreground">{value}</p>
    </div>
  );
}

function ChartPanel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-border bg-card p-4 shadow-card">
      <h2 className="text-sm font-semibold text-foreground">{title}</h2>
      <div className="mt-4 h-72">{children}</div>
    </section>
  );
}

function StatusBadge({ status, active = true }: { status?: string | null; active?: boolean }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${active ? "bg-emerald-500/10 text-emerald-700" : "bg-amber-500/10 text-amber-700"}`}>
      {labelize(status || (active ? "active" : "inactive"))}
    </span>
  );
}

export default function SuperAdminInstitutes() {
  const [activeTab, setActiveTab] = useState<PortalTab>("overview");
  const [schools, setSchools] = useState<SchoolRecord[]>([]);
  const [selectedSchoolId, setSelectedSchoolId] = useState<number | null>(null);
  const [portal, setPortal] = useState<InstitutePortalPayload | null>(null);
  const [platform, setPlatform] = useState<Record<string, unknown>>({});
  const [finance, setFinance] = useState<Record<string, unknown>>({});
  const [assets, setAssets] = useState<Record<string, unknown>>({});
  const [assetRows, setAssetRows] = useState<Array<Record<string, unknown>>>([]);
  const [realtimeStatus, setRealtimeStatus] = useState<"connected" | "closed" | "error">("closed");
  const [activityFeed, setActivityFeed] = useState<ChartRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    Promise.all([fetchSchools(), fetchPlatformAnalytics()])
      .then(([schoolRows, analytics]) => {
        setSchools(schoolRows);
        setSelectedSchoolId((current) => current ?? schoolRows[0]?.id ?? null);
        setPlatform(analytics);
        setActivityFeed(asArray(analytics.activityFeed));
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load platform analytics"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedSchoolId) return;
    setError("");
    Promise.allSettled([
      fetchInstitutePortal(selectedSchoolId),
      fetchFinanceAnalytics({ school_id: selectedSchoolId }),
      fetchAssetAnalytics({ school_id: selectedSchoolId }),
      fetchAssets({ school_id: selectedSchoolId }),
    ])
      .then(([portalResult, financeResult, assetResult, assetListResult]) => {
        if (portalResult.status === "fulfilled") setPortal(portalResult.value);
        if (financeResult.status === "fulfilled") setFinance(financeResult.value);
        if (assetResult.status === "fulfilled") setAssets(assetResult.value);
        if (assetListResult.status === "fulfilled") setAssetRows(assetListResult.value);
        const rejected = [portalResult, financeResult, assetResult, assetListResult].find((result) => result.status === "rejected");
        if (rejected && portalResult.status !== "fulfilled") {
          setError(rejected.reason instanceof Error ? rejected.reason.message : "Unable to load institute analytics");
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load institute analytics"));
  }, [selectedSchoolId]);

  useEffect(() => {
    const socket = openRealtimeSocket(["analytics", "operations", "finance"], (message: RealtimeMessage) => {
      if (message.event === "dashboard.snapshot") {
        setPlatform((current) => ({ ...current, ...(asObject(message.payload) as Record<string, unknown>) }));
      } else {
        setActivityFeed((current) => [message as unknown as ChartRow, ...current].slice(0, 12));
      }
    }, { onStatus: setRealtimeStatus });
    const loadDatabaseEvents = () => {
      fetchRealtimeEvents({ channels: "analytics,operations,finance" })
        .then((events) => setActivityFeed((current) => [...events, ...current].slice(0, 12) as ChartRow[]))
        .catch(() => undefined);
    };
    loadDatabaseEvents();
    const interval = window.setInterval(loadDatabaseEvents, 15000);
    return () => {
      socket?.close();
      window.clearInterval(interval);
    };
  }, []);

  const selectedSchool = useMemo(
    () => schools.find((school) => school.id === selectedSchoolId) ?? portal?.school ?? null,
    [portal?.school, schools, selectedSchoolId],
  );
  const kpis = asObject(platform.kpis);
  const charts = asObject(platform.charts);
  const financeTotals = asObject(finance.totals);
  const instituteFinanceRows = asArray(finance.instituteFinance);
  const assetTotals = asObject(assets.totals);

  const tabs: Array<{ id: PortalTab; label: string; icon: typeof BarChart3 }> = [
    { id: "overview", label: "Overview", icon: BarChart3 },
    { id: "institutes", label: "Institute Analytics", icon: Building2 },
    { id: "finance", label: "Finance", icon: WalletCards },
    { id: "assets", label: "Assets", icon: PackageCheck },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">Super Admin Command Center</h1>
          <p className="mt-1 text-sm text-muted-foreground">Platform analytics, institute monitoring, finance intelligence, and asset lifecycle visibility.</p>
        </div>
        <div className="flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-2 text-xs text-muted-foreground">
          <Radio className={`h-4 w-4 ${realtimeStatus === "connected" ? "text-emerald-600" : "text-amber-600"}`} />
          Realtime {realtimeStatus}
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      )}

      <div className="flex gap-2 overflow-x-auto rounded-lg border border-border bg-card p-1 shadow-card">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`inline-flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              activeTab === tab.id ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"
            }`}
          >
            <tab.icon className="h-4 w-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {loading && (
        <div className="rounded-lg border border-border bg-card p-10 text-center text-sm text-muted-foreground shadow-card">
          <Loader2 className="mx-auto mb-3 h-5 w-5 animate-spin" />
          Loading enterprise analytics...
        </div>
      )}

      {!loading && activeTab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard label="Institutes" value={num(kpis.totalInstitutes).toLocaleString()} icon={Building2} />
            <MetricCard label="Students" value={num(kpis.totalActiveStudents).toLocaleString()} icon={Users} tone="green" />
            <MetricCard label="Teachers" value={num(kpis.totalTeachers).toLocaleString()} icon={GraduationCap} tone="amber" />
            <MetricCard label="Active Users" value={num(kpis.activeUsers).toLocaleString()} icon={Activity} tone="rose" />
            <MetricCard label="Monthly Revenue" value={currency(kpis.monthlyRevenue)} icon={ReceiptIndianRupee} tone="green" />
            <MetricCard label="Pending Dues" value={currency(kpis.pendingDues)} icon={Landmark} tone="amber" />
            <MetricCard label="API Health" value={String(kpis.apiHealth || "operational")} icon={ShieldCheck} />
            <MetricCard label="Uptime" value={formatUptime(kpis.serverUptimeSeconds)} icon={Cpu} tone="green" />
          </div>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <ChartPanel title="Monthly Revenue">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={asArray(charts.monthlyRevenueAreaChart)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="month" />
                  <YAxis />
                  <Tooltip formatter={(value) => currency(value)} />
                  <Area type="monotone" dataKey="revenue" stroke="#059669" fill="#059669" fillOpacity={0.16} />
                </AreaChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Institute Activity Heatmap">
              <div className="grid h-full grid-cols-2 gap-3 md:grid-cols-3">
                {asArray(charts.instituteHeatmap).slice(0, 9).map((item) => (
                  <div key={String(item.school)} className="flex flex-col justify-between rounded-md bg-muted p-3">
                    <span className="line-clamp-2 text-sm font-medium text-foreground">{item.school}</span>
                    <span className="mt-4 text-2xl font-semibold tabular-nums text-primary">{num(item.activityScore)}</span>
                  </div>
                ))}
              </div>
            </ChartPanel>
          </div>

          <section className="rounded-lg border border-border bg-card p-4 shadow-card">
            <h2 className="text-sm font-semibold text-foreground">Realtime Activity Feed</h2>
            <div className="mt-4 divide-y divide-border">
              {activityFeed.length === 0 && <p className="py-6 text-sm text-muted-foreground">No recent platform activity yet.</p>}
              {activityFeed.map((event, index) => (
                <div key={`${event.id || index}`} className="flex items-center justify-between gap-4 py-3 text-sm">
                  <div>
                    <p className="font-medium text-foreground">{String(event.event || "dashboard.snapshot")}</p>
                    <p className="text-xs text-muted-foreground">{String(event.channel || "analytics")}</p>
                  </div>
                  <span className="text-xs text-muted-foreground">{String(event.createdAt || "live")}</span>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}

      {!loading && activeTab === "institutes" && (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-[320px_1fr]">
          <aside className="space-y-3">
            {schools.map((school) => (
              <button
                key={school.id}
                type="button"
                onClick={() => setSelectedSchoolId(school.id)}
                className={`w-full rounded-lg border p-4 text-left shadow-card transition-colors ${
                  selectedSchoolId === school.id ? "border-primary bg-primary/5" : "border-border bg-card hover:border-primary/40"
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-foreground">{school.name}</p>
                    <p className="mt-1 truncate text-xs text-muted-foreground">{school.city || school.address || "No location set"}</p>
                  </div>
                  <StatusBadge status={school.subscriptionStatus} active={school.active} />
                </div>
                <div className="mt-4 grid grid-cols-3 gap-2 text-xs text-muted-foreground">
                  <span>{school.studentCount} students</span>
                  <span>{school.teacherCount} teachers</span>
                  <span>{school.staffMemberCount || school.staffCount} staff</span>
                </div>
              </button>
            ))}
          </aside>
          <div className="space-y-6">
            <div className="rounded-lg border border-border bg-card p-5 shadow-card">
              <h2 className="text-lg font-semibold text-foreground">{selectedSchool?.name || "Select an institute"}</h2>
              <div className="mt-5 grid grid-cols-2 gap-3 lg:grid-cols-5">
                {[
                  ["Students", portal?.students.length ?? selectedSchool?.studentCount],
                  ["Teachers", portal?.teachers.length ?? selectedSchool?.teacherCount],
                  ["Staff", portal?.staff.length ?? selectedSchool?.staffMemberCount ?? selectedSchool?.staffCount],
                  ["Admins", portal?.admins.length ?? selectedSchool?.adminCount],
                  ["Plan", labelize(selectedSchool?.subscriptionPlan)],
                ].map(([label, value]) => (
                  <div key={String(label)} className="rounded-md bg-muted p-3">
                    <p className="text-xs text-muted-foreground">{label}</p>
                    <p className="mt-1 truncate text-base font-semibold text-foreground">{String(value ?? 0)}</p>
                  </div>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
              <ChartPanel title="Student Distribution">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={asArray(charts.instituteWiseTotalStudentsHistogram)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                    <XAxis dataKey="name" hide />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="students" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </ChartPanel>
              <ChartPanel title="Teacher Allocation">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={asArray(charts.teacherAllocationGraph)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                    <XAxis dataKey="school" hide />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="teachers" fill="#0891b2" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="classes" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </ChartPanel>
            </div>
          </div>
        </div>
      )}

      {!loading && activeTab === "finance" && (
        <div className="space-y-6">
          <div className="rounded-lg border border-border bg-card p-4 shadow-card">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold text-foreground">Institute Finance View</h2>
                <p className="mt-1 text-xs text-muted-foreground">{selectedSchool?.name || "Selected institute"}</p>
              </div>
              <select
                value={selectedSchoolId ?? ""}
                onChange={(event) => setSelectedSchoolId(Number(event.target.value))}
                className="h-9 rounded-md border border-border bg-background px-3 text-sm text-foreground outline-none"
              >
                {schools.map((school) => (
                  <option key={school.id} value={school.id}>{school.name}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <MetricCard label="Collected" value={currency(financeTotals.collected)} icon={ReceiptIndianRupee} tone="green" />
            <MetricCard label="Pending Dues" value={currency(financeTotals.pendingDues)} icon={Landmark} tone="amber" />
            <MetricCard label="Expenses" value={currency(financeTotals.operatingExpenses)} icon={WalletCards} tone="rose" />
            <MetricCard label="Payroll" value={currency(financeTotals.payroll)} icon={Users} />
            <MetricCard label="Net Cash Flow" value={currency(financeTotals.netCashFlow)} icon={Activity} tone="green" />
          </div>
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <ChartPanel title="Institute-wise Collections">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={instituteFinanceRows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="school" hide />
                  <YAxis />
                  <Tooltip formatter={(value) => currency(value)} />
                  <Bar dataKey="collected" fill="#059669" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="pendingDues" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Institute Net Cash Flow">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={instituteFinanceRows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="school" hide />
                  <YAxis />
                  <Tooltip formatter={(value) => currency(value)} />
                  <Bar dataKey="netCashFlow" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Cash Flow Monitoring">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={asArray(finance.monthlyCashFlow)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="month" />
                  <YAxis />
                  <Tooltip formatter={(value) => currency(value)} />
                  <Area dataKey="revenue" stroke="#059669" fill="#059669" fillOpacity={0.15} />
                  <Area dataKey="expenses" stroke="#e11d48" fill="#e11d48" fillOpacity={0.1} />
                  <Area dataKey="payroll" stroke="#2563eb" fill="#2563eb" fillOpacity={0.1} />
                </AreaChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Expense Categories">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={asArray(finance.expenseCategories)} dataKey="amount" nameKey="category" innerRadius={58} outerRadius={96}>
                    {asArray(finance.expenseCategories).map((_, index) => (
                      <Cell key={index} fill={chartColors[index % chartColors.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value) => currency(value)} />
                </PieChart>
              </ResponsiveContainer>
            </ChartPanel>
          </div>
        </div>
      )}

      {!loading && activeTab === "assets" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <MetricCard label="Assets" value={num(assetTotals.assets).toLocaleString()} icon={PackageCheck} />
            <MetricCard label="Purchase Cost" value={currency(assetTotals.purchaseCost)} icon={Landmark} />
            <MetricCard label="Current Value" value={currency(assetTotals.currentValue)} icon={WalletCards} tone="green" />
            <MetricCard label="Depreciation" value={currency(assetTotals.depreciation)} icon={BarChart3} tone="amber" />
            <MetricCard label="Maintenance Alerts" value={num(assetTotals.maintenanceAlerts).toLocaleString()} icon={AlertCircle} tone="rose" />
          </div>
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <ChartPanel title="Asset Utilization">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={asArray(assets.categoryBreakdown)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="category" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="averageUtilization" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartPanel>
            <ChartPanel title="Lifecycle Status">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={asArray(assets.lifecycleStatus)} dataKey="count" nameKey="status" outerRadius={100}>
                    {asArray(assets.lifecycleStatus).map((_, index) => (
                      <Cell key={index} fill={chartColors[index % chartColors.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </ChartPanel>
          </div>
          <section className="overflow-hidden rounded-lg border border-border bg-card shadow-card">
            <div className="border-b border-border p-4">
              <h2 className="text-sm font-semibold text-foreground">Institute Asset Register</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[860px] text-sm">
                <thead className="bg-muted/50 text-left text-xs uppercase text-muted-foreground">
                  <tr>
                    <th className="px-5 py-3 font-medium">Asset</th>
                    <th className="px-5 py-3 font-medium">Category</th>
                    <th className="px-5 py-3 font-medium">Value</th>
                    <th className="px-5 py-3 font-medium">Utilization</th>
                    <th className="px-5 py-3 font-medium">Maintenance</th>
                    <th className="px-5 py-3 font-medium">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {assetRows.map((asset) => (
                    <tr key={String(asset.id)}>
                      <td className="px-5 py-3">
                        <p className="font-medium text-foreground">{String(asset.name)}</p>
                        <p className="font-mono text-xs text-muted-foreground">{String(asset.assetTag)}</p>
                      </td>
                      <td className="px-5 py-3 text-muted-foreground">{String(asset.category)}</td>
                      <td className="px-5 py-3 tabular-nums text-muted-foreground">{currency(asset.currentValue)}</td>
                      <td className="px-5 py-3 text-muted-foreground">{num(asset.utilizationPercent)}%</td>
                      <td className="px-5 py-3 text-muted-foreground">{String(asset.maintenanceDueOn || "Not scheduled")}</td>
                      <td className="px-5 py-3"><StatusBadge status={String(asset.lifecycleStatus)} active={asset.lifecycleStatus === "active"} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
