import { Link } from "react-router-dom";
import { ShieldOff } from "lucide-react";

export default function Unauthorized() {
  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4">
      <div className="text-center">
        <ShieldOff className="w-16 h-16 text-destructive mx-auto mb-4" />
        <h1 className="text-2xl font-semibold text-foreground mb-2">Access Denied</h1>
        <p className="text-muted-foreground mb-6">You don't have permission to access this page.</p>
        <Link to="/login" className="text-primary font-medium hover:underline">Back to Login</Link>
      </div>
    </div>
  );
}
