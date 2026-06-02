import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { AlertCircle, Bell, Bot, CheckCircle2, LayoutDashboard, Workflow } from "lucide-react";
import { fetchWorkspace, type WorkspacePayload } from "@/lib/api";

const toneClass: Record<string, string> = {
  success: "text-[hsl(var(--success))]",
  warning: "text-[hsl(var(--warning))]",
  neutral: "text-foreground",
};

const roleTitle: Record<string, string> = {
  PRINCIPAL: "Principal Workspace",
  MANAGEMENT: "Management Workspace",
  ACCOUNTANT: "Accountant Workspace",
  HR: "HR Workspace",
  LIBRARIAN: "Librarian Workspace",
  TRANSPORT_MANAGER: "Transport Manager Workspace",
  SECURITY_GUARD: "Security Workspace",
};

export default function EnterpriseWorkspace() {
  const [data, setData] = useState<WorkspacePayload | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    fetchWorkspace()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Unable to load workspace"))
      .finally(() => setLoading(false));
  }, []);

  const title = data ? roleTitle[data.role] || `${data.role.replace("_", " ")} Workspace` : "Workspace";

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground">{title}</h1>
          <p className="text-sm text-muted-foreground mt-1">
            {data?.schoolName || (data?.scope === "global" ? "Platform-wide" : "Institute workspace")}
          </p>
        </div>
        <div className="h-10 px-3 rounded-lg bg-primary/10 text-primary flex items-center gap-2 text-sm font-medium">
          <LayoutDashboard className="w-4 h-4" />
          {loading ? "Loading" : data?.scope === "global" ? "Global" : "School"}
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {(data?.metrics || []).slice(0, 8).map((metric, index) => (
          <motion.div
            key={metric.label}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.04 }}
            className="bg-card rounded-lg shadow-card p-5"
          >
            <p className="text-sm text-muted-foreground">{metric.label}</p>
            <p className={`text-2xl font-semibold mt-2 tabular-nums ${toneClass[metric.tone || "neutral"]}`}>
              {typeof metric.value === "number" ? metric.value.toLocaleString() : metric.value}
            </p>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <section className="xl:col-span-2 bg-card rounded-lg shadow-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Workflow className="w-4 h-4 text-primary" />
            <h2 className="text-base font-semibold text-foreground">Workflows</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {(data?.workflows || []).map((item) => (
              <div key={item} className="flex items-center gap-3 rounded-lg border border-border bg-background px-3 py-3">
                <CheckCircle2 className="w-4 h-4 text-[hsl(var(--success))]" />
                <span className="text-sm text-foreground">{item}</span>
              </div>
            ))}
          </div>
        </section>

        <section className="bg-card rounded-lg shadow-card p-5">
          <div className="flex items-center gap-2 mb-4">
            <Bot className="w-4 h-4 text-primary" />
            <h2 className="text-base font-semibold text-foreground">AI Automation</h2>
          </div>
          <div className="space-y-3">
            {(data?.automations || []).map((item) => (
              <div key={item} className="rounded-lg bg-background border border-border px-3 py-3 text-sm text-foreground">
                {item}
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="bg-card rounded-lg shadow-card p-5">
        <div className="flex items-center gap-2 mb-4">
          <Bell className="w-4 h-4 text-primary" />
          <h2 className="text-base font-semibold text-foreground">Notifications</h2>
        </div>
        <div className="divide-y divide-border">
          {(data?.notifications || []).length ? (
            data?.notifications.map((item) => (
              <div key={item.id} className="py-3">
                <div className="flex items-center justify-between gap-3">
                  <p className="text-sm font-medium text-foreground">{item.title}</p>
                  <span className="text-[11px] uppercase text-muted-foreground">{item.deliveryStatus}</span>
                </div>
                <p className="text-sm text-muted-foreground mt-1">{item.body}</p>
              </div>
            ))
          ) : (
            <div className="py-8 text-sm text-muted-foreground text-center">No notifications found.</div>
          )}
        </div>
      </section>
    </div>
  );
}
