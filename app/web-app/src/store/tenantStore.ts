import { create } from "zustand";

export type SubscriptionPlan = "basic" | "pro" | "enterprise";
export type SubscriptionStatus = "active" | "trial" | "expired" | "cancelled";

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  logo_url: string | null;
  primary_color: string;
  plan: SubscriptionPlan;
}

export interface Subscription {
  id: string;
  tenant_id: string;
  plan: SubscriptionPlan;
  status: SubscriptionStatus;
  start_date: string;
  end_date: string | null;
}

interface TenantState {
  tenant: Tenant | null;
  subscription: Subscription | null;
  isLoaded: boolean;
  setTenant: (tenant: Tenant | null) => void;
  setSubscription: (sub: Subscription | null) => void;
  setLoaded: (loaded: boolean) => void;
  clear: () => void;
}

export const useTenantStore = create<TenantState>()((set) => ({
  tenant: null,
  subscription: null,
  isLoaded: false,
  setTenant: (tenant) => set({ tenant }),
  setSubscription: (subscription) => set({ subscription }),
  setLoaded: (isLoaded) => set({ isLoaded }),
  clear: () => set({ tenant: null, subscription: null, isLoaded: false }),
}));

export async function fetchTenantForUser(userId: string): Promise<{ tenant: Tenant | null; subscription: Subscription | null }> {
  return {
    tenant: {
      id: "demo-school",
      name: "Bubblebytez Academy",
      slug: "bubblebytez-academy",
      logo_url: null,
      primary_color: "#2563eb",
      plan: "enterprise",
    },
    subscription: {
      id: `sub-${userId}`,
      tenant_id: "demo-school",
      plan: "enterprise",
      status: "active",
      start_date: new Date().toISOString(),
      end_date: null,
    },
  };
}

// Plan-based feature access
const PLAN_FEATURES: Record<SubscriptionPlan, string[]> = {
  basic: ["students", "attendance", "timetable", "homework"],
  pro: ["students", "attendance", "timetable", "homework", "finance", "analytics", "library", "assignments", "exams"],
  enterprise: ["all"],
};

export function hasFeature(feature: string, plan?: SubscriptionPlan | null): boolean {
  if (!plan) return false;
  if (plan === "enterprise") return true;
  return PLAN_FEATURES[plan]?.includes(feature) ?? false;
}

export function isSubscriptionActive(status?: SubscriptionStatus | null): boolean {
  return status === "active" || status === "trial";
}
