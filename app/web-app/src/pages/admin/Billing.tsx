import { useTenant } from "@/hooks/useTenant";
import { Check, Crown, Zap, Building2 } from "lucide-react";

const plans = [
  {
    name: "Basic",
    key: "basic" as const,
    price: "₹29",
    period: "/month",
    icon: Zap,
    features: ["Students Management", "Attendance Tracking", "Timetable", "Homework"],
    color: "border-border",
  },
  {
    name: "Professional",
    key: "pro" as const,
    price: "₹79",
    period: "/month",
    icon: Crown,
    features: ["Everything in Basic", "Finance Module", "Analytics & Reports", "Library Management", "Assignments & Exams"],
    color: "border-primary",
    popular: true,
  },
  {
    name: "Enterprise",
    key: "enterprise" as const,
    price: "₹199",
    period: "/month",
    icon: Building2,
    features: ["Everything in Pro", "Unlimited Modules", "Priority Support", "Custom Branding", "API Access", "Multi-campus"],
    color: "border-accent",
  },
];

export default function Billing() {
  const { tenant, subscription, plan } = useTenant();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Billing & Subscription</h1>
        <p className="text-sm text-muted-foreground mt-1">Manage your institute's subscription plan</p>
      </div>

      {/* Current Plan Info */}
      <div className="bg-card rounded-xl border border-border p-6">
        <h2 className="text-lg font-medium text-foreground mb-4">Current Plan</h2>
        <div className="flex flex-wrap items-center gap-4">
          <span className="px-3 py-1 bg-primary/10 text-primary rounded-full text-sm font-medium capitalize">
            {plan || "No Plan"}
          </span>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${
            subscription?.status === "active" ? "bg-[hsl(var(--success))]/10 text-[hsl(var(--success))]" :
            subscription?.status === "trial" ? "bg-[hsl(var(--warning))]/10 text-[hsl(var(--warning))]" :
            "bg-destructive/10 text-destructive"
          }`}>
            {subscription?.status || "Inactive"}
          </span>
          {subscription?.end_date && (
            <span className="text-sm text-muted-foreground">
              Renews: {new Date(subscription.end_date).toLocaleDateString()}
            </span>
          )}
        </div>
      </div>

      {/* Plans Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {plans.map((p) => {
          const isCurrent = plan === p.key;
          return (
            <div
              key={p.key}
              className={`relative bg-card rounded-xl border-2 ${isCurrent ? "border-primary" : p.color} p-6 flex flex-col`}
            >
              {p.popular && (
                <span className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 bg-primary text-primary-foreground text-xs font-medium rounded-full">
                  Most Popular
                </span>
              )}
              <div className="flex items-center gap-2 mb-4">
                <p.icon className="w-5 h-5 text-primary" />
                <h3 className="text-lg font-semibold text-foreground">{p.name}</h3>
              </div>
              <div className="mb-6">
                <span className="text-3xl font-bold text-foreground">{p.price}</span>
                <span className="text-muted-foreground text-sm">{p.period}</span>
              </div>
              <ul className="space-y-2.5 flex-1 mb-6">
                {p.features.map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Check className="w-4 h-4 text-primary shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>
              <button
                disabled={isCurrent}
                className={`w-full py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isCurrent
                    ? "bg-muted text-muted-foreground cursor-default"
                    : "bg-primary text-primary-foreground hover:bg-primary/90"
                }`}
              >
                {isCurrent ? "Current Plan" : "Upgrade"}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
