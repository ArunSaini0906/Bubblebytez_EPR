import { create } from "zustand";
import { fetchTenantForUser, useTenantStore } from "./tenantStore";
import { clearStoredToken, getStoredUser } from "@/lib/api";

export type UserRole =
  | "SUPER_ADMIN"
  | "ADMIN"
  | "PRINCIPAL"
  | "MANAGEMENT"
  | "TEACHER"
  | "ACCOUNTANT"
  | "HR"
  | "STUDENT"
  | "STAFF"
  | "PARENT"
  | "LIBRARIAN"
  | "TRANSPORT_MANAGER"
  | "BUS_OPERATOR"
  | "SECURITY_GUARD";

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  school_id?: number | null;
  tenant_id?: string | null;
  active?: boolean;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  setUser: (user: User | null) => void;
  setLoading: (loading: boolean) => void;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()((set) => ({
  user: null,
  isAuthenticated: false,
  isLoading: false,
  setUser: (user) => set({ user, isAuthenticated: !!user }),
  setLoading: (isLoading) => set({ isLoading }),
  logout: async () => {
    clearStoredToken();
    useTenantStore.getState().clear();
    set({ user: null, isAuthenticated: false });
  },
}));

export async function hydrateStoredAuth(): Promise<User | null> {
  const user = getStoredUser();
  if (!user) {
    useTenantStore.getState().setLoaded(true);
    return null;
  }

  if (user.role === "SUPER_ADMIN") {
    useTenantStore.getState().clear();
    useTenantStore.getState().setLoaded(true);
    return user;
  }

  const { tenant, subscription } = await fetchTenantForUser(user.id);
  const { setTenant, setSubscription, setLoaded } = useTenantStore.getState();
  setTenant(tenant);
  setSubscription(subscription);
  setLoaded(true);
  return user;
}

export const roleRedirectMap: Record<UserRole, string> = {
  SUPER_ADMIN: "/super-admin/institutes",
  ADMIN: "/admin",
  PRINCIPAL: "/principal",
  MANAGEMENT: "/management",
  TEACHER: "/teacher",
  ACCOUNTANT: "/accountant",
  HR: "/hr",
  STUDENT: "/student",
  STAFF: "/staff",
  TRANSPORT_MANAGER: "/transport-manager",
  BUS_OPERATOR: "/staff/transport",
  PARENT: "/parent",
  LIBRARIAN: "/librarian",
  SECURITY_GUARD: "/security",
};
