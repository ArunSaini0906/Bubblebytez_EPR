import { ReactNode } from "react";
import { useTenant } from "@/hooks/useTenant";
import { Lock } from "lucide-react";

interface Props {
  feature: string;
  children: ReactNode;
  fallback?: ReactNode;
}

export function FeatureGate({ feature, children, fallback }: Props) {
  const { checkFeature, plan } = useTenant();

  if (checkFeature(feature)) {
    return <>{children}</>;
  }

  return (
    <>
      {fallback || (
        <div className="flex flex-col items-center justify-center p-8 bg-muted/50 rounded-xl border border-border text-center">
          <div className="w-12 h-12 bg-muted rounded-full flex items-center justify-center mb-3">
            <Lock className="w-6 h-6 text-muted-foreground" />
          </div>
          <h3 className="text-lg font-semibold text-foreground mb-1">Feature Locked</h3>
          <p className="text-sm text-muted-foreground mb-4">
            This feature requires a higher plan. You're currently on the <span className="font-medium capitalize">{plan || "free"}</span> plan.
          </p>
          <a
            href="/admin/billing"
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors"
          >
            Upgrade Plan
          </a>
        </div>
      )}
    </>
  );
}
