import { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { useTenant } from "@/hooks/useTenant";

interface Props {
  children: ReactNode;
}

export function SubscriptionGuard({ children }: Props) {
  const { subscription, isLoaded } = useTenant();

  if (!isLoaded) return null;

  // If subscription exists and is expired/cancelled, redirect to billing
  if (subscription && subscription.status !== "active" && subscription.status !== "trial") {
    return <Navigate to="/admin/billing" replace />;
  }

  return <>{children}</>;
}
