import { useTenantStore, hasFeature, isSubscriptionActive } from "@/store/tenantStore";

export function useTenant() {
  const { tenant, subscription, isLoaded } = useTenantStore();

  return {
    tenant,
    subscription,
    isLoaded,
    tenantName: tenant?.name || "Bubblebytez Platform",
    tenantLogo: tenant?.logo_url,
    plan: tenant?.plan || subscription?.plan || null,
    isActive: isSubscriptionActive(subscription?.status),
    checkFeature: (feature: string) => hasFeature(feature, tenant?.plan || subscription?.plan),
  };
}
