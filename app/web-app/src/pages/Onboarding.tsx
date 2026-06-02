import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import { Building, Mail, Lock, User, Phone, Globe, Check, Zap, Crown, Building2 } from "lucide-react";
import { supabase } from "@/integrations/supabase/client";
import { toast } from "sonner";
import type { Database } from "@/integrations/supabase/types";
import { BrandLogo } from "@/components/BrandLogo";

type SubPlan = Database["public"]["Enums"]["subscription_plan"];

const planInfo: Record<SubPlan, { name: string; icon: React.ElementType; price: string }> = {
  basic: { name: "Basic", icon: Zap, price: "₹29/mo" },
  pro: { name: "Professional", icon: Crown, price: "₹79/mo" },
  enterprise: { name: "Enterprise", icon: Building2, price: "₹199/mo" },
};

export default function Onboarding() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [selectedPlan, setSelectedPlan] = useState<SubPlan>((searchParams.get("plan") as SubPlan) || "basic");
  const [form, setForm] = useState({ instituteName: "", slug: "", adminName: "", email: "", password: "", phone: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const updateForm = (key: string, value: string) => setForm((p) => ({ ...p, [key]: value }));

  const generateSlug = (name: string) => name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

  const handleSubmit = async () => {
    setError("");
    if (!form.instituteName || !form.adminName || !form.email || !form.password) {
      setError("Please fill all required fields");
      return;
    }
    if (form.password.length < 6) {
      setError("Password must be at least 6 characters");
      return;
    }

    setLoading(true);
    try {
      // 1. Sign up admin user
      const { data: authData, error: signUpError } = await supabase.auth.signUp({
        email: form.email,
        password: form.password,
        options: {
          data: { full_name: form.adminName, role: "admin" },
          emailRedirectTo: window.location.origin,
        },
      });

      if (signUpError) throw signUpError;
      if (!authData.user) throw new Error("Signup failed");

      // 2. Create tenant
      const slug = form.slug || generateSlug(form.instituteName);
      const { data: tenant, error: tenantError } = await supabase
        .from("tenants")
        .insert({ name: form.instituteName, slug, plan: selectedPlan })
        .select()
        .single();

      if (tenantError) throw tenantError;

      // 3. Create subscription
      const { error: subError } = await supabase
        .from("subscriptions")
        .insert({ tenant_id: tenant.id, plan: selectedPlan, status: "trial" });

      if (subError) throw subError;

      // 4. Link profile to tenant
      const { error: profileError } = await supabase
        .from("profiles")
        .update({ tenant_id: tenant.id })
        .eq("user_id", authData.user.id);

      if (profileError) throw profileError;

      setStep(3);
      toast.success("Institute created! Check your email to verify, then sign in.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4">
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="w-full max-w-lg">
        <div className="bg-card rounded-2xl shadow-card p-8">
          {/* Header */}
          <BrandLogo className="mb-6" />

          {/* Step indicators */}
          <div className="flex items-center gap-2 mb-6">
            {[1, 2, 3].map((s) => (
              <div key={s} className={`h-1.5 flex-1 rounded-full transition-colors ${step >= s ? "bg-primary" : "bg-muted"}`} />
            ))}
          </div>

          {/* Step 1: Plan Selection */}
          {step === 1 && (
            <div>
              <h1 className="text-xl font-semibold text-foreground mb-1">Choose Your Plan</h1>
              <p className="text-sm text-muted-foreground mb-6">Start with a 14-day free trial on any plan</p>
              <div className="space-y-3">
                {(Object.keys(planInfo) as SubPlan[]).map((key) => {
                  const p = planInfo[key];
                  const active = selectedPlan === key;
                  return (
                    <button key={key} onClick={() => setSelectedPlan(key)}
                      className={`w-full flex items-center gap-4 p-4 rounded-xl border-2 transition-all text-left ${active ? "border-primary bg-primary/5" : "border-border hover:border-muted-foreground"}`}>
                      <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${active ? "bg-primary/10" : "bg-muted"}`}>
                        <p.icon className={`w-5 h-5 ${active ? "text-primary" : "text-muted-foreground"}`} />
                      </div>
                      <div className="flex-1">
                        <span className="text-sm font-semibold text-foreground">{p.name}</span>
                        <p className="text-xs text-muted-foreground">{p.price}</p>
                      </div>
                      {active && <Check className="w-5 h-5 text-primary" />}
                    </button>
                  );
                })}
              </div>
              <button onClick={() => setStep(2)} className="w-full mt-6 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors">
                Continue
              </button>
            </div>
          )}

          {/* Step 2: Institute & Admin Details */}
          {step === 2 && (
            <div>
              <h1 className="text-xl font-semibold text-foreground mb-1">Set Up Your Institute</h1>
              <p className="text-sm text-muted-foreground mb-6">Create your institute and admin account</p>

              {error && <div className="text-sm text-destructive bg-destructive/10 px-3 py-2 rounded-lg mb-4">{error}</div>}

              <div className="space-y-4">
                <div>
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Institute Name *</label>
                  <div className="relative">
                    <Building className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input type="text" value={form.instituteName} onChange={(e) => { updateForm("instituteName", e.target.value); updateForm("slug", generateSlug(e.target.value)); }}
                      placeholder="e.g. Springfield Academy"
                      className="w-full pl-10 pr-4 py-2.5 bg-background border border-border rounded-lg text-sm text-foreground outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Institute Slug</label>
                  <div className="relative">
                    <Globe className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input type="text" value={form.slug} onChange={(e) => updateForm("slug", e.target.value)}
                      placeholder="springfield-academy"
                      className="w-full pl-10 pr-4 py-2.5 bg-background border border-border rounded-lg text-sm text-foreground outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                  </div>
                </div>

                <hr className="border-border" />

                <div>
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Admin Name *</label>
                  <div className="relative">
                    <User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input type="text" value={form.adminName} onChange={(e) => updateForm("adminName", e.target.value)}
                      placeholder="Your full name"
                      className="w-full pl-10 pr-4 py-2.5 bg-background border border-border rounded-lg text-sm text-foreground outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Admin Email *</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input type="email" value={form.email} onChange={(e) => updateForm("email", e.target.value)}
                      placeholder="admin@institute.com"
                      className="w-full pl-10 pr-4 py-2.5 bg-background border border-border rounded-lg text-sm text-foreground outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Password *</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input type="password" value={form.password} onChange={(e) => updateForm("password", e.target.value)}
                      placeholder="Min 6 characters"
                      className="w-full pl-10 pr-4 py-2.5 bg-background border border-border rounded-lg text-sm text-foreground outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                  </div>
                </div>

                <div>
                  <label className="text-sm font-medium text-foreground mb-1.5 block">Phone (optional)</label>
                  <div className="relative">
                    <Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                    <input type="tel" value={form.phone} onChange={(e) => updateForm("phone", e.target.value)}
                      placeholder="+1 (555) 000-0000"
                      className="w-full pl-10 pr-4 py-2.5 bg-background border border-border rounded-lg text-sm text-foreground outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                  </div>
                </div>
              </div>

              <div className="flex gap-3 mt-6">
                <button onClick={() => setStep(1)} className="flex-1 py-2.5 bg-muted text-foreground rounded-lg text-sm font-medium hover:bg-muted/80 transition-colors">
                  Back
                </button>
                <button onClick={handleSubmit} disabled={loading}
                  className="flex-1 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors disabled:opacity-50">
                  {loading ? "Creating..." : "Create Institute"}
                </button>
              </div>
            </div>
          )}

          {/* Step 3: Success */}
          {step === 3 && (
            <div className="text-center py-6">
              <div className="w-16 h-16 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-4">
                <Check className="w-8 h-8 text-primary" />
              </div>
              <h1 className="text-xl font-semibold text-foreground mb-2">Institute Created!</h1>
              <p className="text-sm text-muted-foreground mb-6">
                Your institute <strong>{form.instituteName}</strong> is ready. Check your email to verify your account, then sign in.
              </p>
              <button onClick={() => navigate("/login")}
                className="w-full py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors">
                Go to Login
              </button>
            </div>
          )}
        </div>
      </motion.div>
    </div>
  );
}
