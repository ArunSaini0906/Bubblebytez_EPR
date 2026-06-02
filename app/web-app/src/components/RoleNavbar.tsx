import { Search, Bell, LogOut, Building2 } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";
import { useAuthStore } from "@/store/authStore";
import { useNavigate } from "react-router-dom";
import { useTenant } from "@/hooks/useTenant";

export function RoleNavbar() {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();
  const { tenantName, plan } = useTenant();
  const isSuperAdmin = user?.role === "SUPER_ADMIN";
  const displayTenant = isSuperAdmin ? "Bubblebytez Platform" : tenantName;
  const displayPlan = isSuperAdmin ? null : plan;

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <header className="h-16 bg-card/80 backdrop-blur-md shadow-border-bottom flex items-center justify-between px-4 lg:px-8 z-10 shrink-0">
      <div className="flex items-center bg-muted rounded-lg px-3 py-1.5 w-full max-w-sm lg:max-w-md focus-within:ring-2 focus-within:ring-primary/20 transition-shadow ml-12 lg:ml-0">
        <Search className="w-4 h-4 text-muted-foreground" />
        <input
          type="text"
          placeholder="Search..."
          className="bg-transparent border-none outline-none text-sm ml-2 w-full placeholder:text-muted-foreground/60"
        />
      </div>
      <div className="flex items-center gap-2">
        <span className="hidden md:inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-full bg-muted text-muted-foreground">
          <Building2 className="w-3 h-3" />
          {displayTenant}
        </span>
        {displayPlan && (
          <span className="hidden md:inline-flex items-center text-[10px] font-medium px-2 py-0.5 rounded-full bg-primary/10 text-primary uppercase">
            {displayPlan}
          </span>
        )}
        {user && (
          <span className="hidden sm:inline-flex items-center text-xs font-medium px-2.5 py-1 rounded-full bg-primary/10 text-primary">
            {user.role}
          </span>
        )}
        <ThemeToggle />
        <button className="relative p-2 text-muted-foreground hover:text-foreground transition-colors rounded-lg hover:bg-surface-hover">
          <Bell className="w-5 h-5" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-destructive rounded-full" />
        </button>
        <button
          onClick={handleLogout}
          className="p-2 text-muted-foreground hover:text-destructive transition-colors rounded-lg hover:bg-surface-hover"
          title="Logout"
        >
          <LogOut className="w-5 h-5" />
        </button>
      </div>
    </header>
  );
}
