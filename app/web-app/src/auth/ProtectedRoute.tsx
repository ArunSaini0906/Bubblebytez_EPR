import { Navigate, Outlet, useLocation } from "react-router-dom";
import { roleRedirectMap, useAuthStore } from "@/store/authStore";
import type { UserRole } from "@/store/authStore";

interface Props {
  allowedRoles: UserRole[];
}

export default function ProtectedRoute({ allowedRoles }: Props) {
  const { user, isAuthenticated, isLoading } = useAuthStore();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (!allowedRoles.includes(user.role)) {
    const redirectPath = roleRedirectMap[user.role];
    if (redirectPath && redirectPath !== location.pathname) {
      return <Navigate to={redirectPath} replace />;
    }
    return <Navigate to="/unauthorized" replace />;
  }

  return <Outlet />;
}
