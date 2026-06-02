import React, { useState, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import { User, Shield, Bell, Palette, Database, Globe, Save, Loader2, Building, Upload, Image } from "lucide-react";
import { useAuthStore } from "@/store/authStore";
import { useInstituteSettings } from "@/hooks/useInstituteSettings";
import { useTenant } from "@/hooks/useTenant";
import { type Tenant, useTenantStore } from "@/store/tenantStore";
import { supabase } from "@/integrations/supabase/client";
import { toast } from "sonner";

const profileSections = [
  {
    title: "Security",
    icon: Shield,
    description: "Password and authentication settings",
    fields: [
      { label: "Password", value: "••••••••••", type: "password" },
      { label: "Two-Factor Auth", value: "Enabled", type: "toggle" },
    ],
  },
  {
    title: "Notifications",
    icon: Bell,
    description: "Configure alert preferences",
    fields: [
      { label: "Email Notifications", value: "Enabled", type: "toggle" },
      { label: "SMS Alerts", value: "Disabled", type: "toggle" },
      { label: "Daily Digest", value: "Enabled", type: "toggle" },
    ],
  },
];

const tabs = [
  { label: "Profile", icon: User },
  { label: "Tenant", icon: Building },
  { label: "Institute", icon: Globe },
  { label: "Security", icon: Shield },
  { label: "Notifications", icon: Bell },
  { label: "Appearance", icon: Palette },
  { label: "Data & Privacy", icon: Database },
];

const COLOR_PRESETS = [
  "#6366f1", "#3b82f6", "#10b981", "#f59e0b", "#ef4444",
  "#8b5cf6", "#ec4899", "#14b8a6", "#f97316", "#06b6d4",
];

export default function SettingsPage() {
  const { user } = useAuthStore();
  const { settings, refetch } = useInstituteSettings();
  const { tenant } = useTenant();
  const { setTenant } = useTenantStore();
  const [activeTab, setActiveTab] = useState("Profile");
  const [saving, setSaving] = useState(false);

  // Institute settings state
  const [instituteName, setInstituteName] = useState("");
  const [instituteEmail, setInstituteEmail] = useState("");
  const [institutePhone, setInstitutePhone] = useState("");
  const [instituteAddress, setInstituteAddress] = useState("");

  // Tenant settings state
  const [tenantName, setTenantName] = useState("");
  const [tenantColor, setTenantColor] = useState("#6366f1");
  const [tenantLogoUrl, setTenantLogoUrl] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setInstituteName(settings.institute_name);
    setInstituteEmail(settings.institute_email || "");
    setInstitutePhone(settings.institute_phone || "");
    setInstituteAddress(settings.institute_address || "");
  }, [settings]);

  useEffect(() => {
    if (tenant) {
      setTenantName(tenant.name);
      setTenantColor(tenant.primary_color || "#6366f1");
      setTenantLogoUrl(tenant.logo_url);
    }
  }, [tenant]);

  const isAdmin = user?.role === "ADMIN";

  const handleSaveInstitute = async () => {
    setSaving(true);
    const { error } = await supabase
      .from("institute_settings")
      .update({
        institute_name: instituteName,
        institute_email: instituteEmail || null,
        institute_phone: institutePhone || null,
        institute_address: instituteAddress || null,
      } satisfies Record<string, string | null>)
      .eq("id", settings.id);
    setSaving(false);
    if (error) {
      toast.error("Failed to save institute settings");
    } else {
      toast.success("Institute settings saved!");
      refetch();
    }
  };

  const handleLogoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !tenant) return;

    if (!file.type.startsWith("image/")) {
      toast.error("Please upload an image file");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      toast.error("Image must be under 2MB");
      return;
    }

    setUploading(true);
    const ext = file.name.split(".").pop();
    const path = `${tenant.id}/logo.${ext}`;

    const { error: uploadError } = await supabase.storage
      .from("tenant-logos")
      .upload(path, file, { upsert: true });

    if (uploadError) {
      toast.error("Failed to upload logo");
      setUploading(false);
      return;
    }

    const { data: urlData } = supabase.storage.from("tenant-logos").getPublicUrl(path);
    const logoUrl = urlData.publicUrl + `?t=${Date.now()}`;
    setTenantLogoUrl(logoUrl);
    setUploading(false);
    toast.success("Logo uploaded!");
  };

  const handleSaveTenant = async () => {
    if (!tenant) return;
    setSaving(true);
    const { data, error } = await supabase
      .from("tenants")
      .update({
        name: tenantName,
        primary_color: tenantColor,
        logo_url: tenantLogoUrl,
      })
      .eq("id", tenant.id)
      .select()
      .single();

    setSaving(false);
    if (error) {
      toast.error("Failed to save tenant settings");
    } else {
      toast.success("Tenant branding saved!");
      if (data) setTenant(data as Tenant);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">Settings</h1>
        <p className="text-sm text-muted-foreground mt-1">Manage your account and institution preferences</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar Nav */}
        <div className="lg:col-span-1">
          <nav className="bg-card rounded-xl shadow-card p-3 space-y-1">
            {tabs.filter(t => (t.label !== "Institute" && t.label !== "Tenant") || isAdmin).map((item) => (
              <button
                key={item.label}
                onClick={() => setActiveTab(item.label)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 text-sm rounded-lg transition-colors ${
                  activeTab === item.label
                    ? "bg-surface-active text-primary font-medium"
                    : "text-muted-foreground hover:bg-surface-hover hover:text-foreground"
                }`}
              >
                <item.icon className="w-4 h-4" />
                {item.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Content */}
        <div className="lg:col-span-3 space-y-6">
          {activeTab === "Profile" && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-card rounded-xl shadow-card p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-background rounded-lg"><User className="w-4 h-4 text-muted-foreground" /></div>
                <div>
                  <h2 className="text-base font-semibold text-foreground">Profile</h2>
                  <p className="text-xs text-muted-foreground">Manage your account details</p>
                </div>
              </div>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <label className="text-sm text-muted-foreground">Full Name</label>
                  <input type="text" defaultValue={user?.name || ""} className="text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2 w-64 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                </div>
                <div className="flex items-center justify-between">
                  <label className="text-sm text-muted-foreground">Email</label>
                  <input type="email" defaultValue={user?.email || ""} className="text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2 w-64 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" readOnly />
                </div>
                <div className="flex items-center justify-between">
                  <label className="text-sm text-muted-foreground">Role</label>
                  <span className="text-sm text-foreground font-medium">{user?.role}</span>
                </div>
              </div>
            </motion.div>
          )}

          {/* Tenant Branding Settings */}
          {activeTab === "Tenant" && isAdmin && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
              <div className="bg-card rounded-xl shadow-card p-6">
                <div className="flex items-center gap-3 mb-6">
                  <div className="p-2 bg-background rounded-lg"><Building className="w-4 h-4 text-muted-foreground" /></div>
                  <div>
                    <h2 className="text-base font-semibold text-foreground">Tenant Branding</h2>
                    <p className="text-xs text-muted-foreground">Customize your institute's name, logo, and theme color</p>
                  </div>
                </div>

                <div className="space-y-6">
                  {/* Institute Name */}
                  <div>
                    <label className="text-sm font-medium text-foreground mb-1.5 block">Institute Name</label>
                    <input type="text" value={tenantName} onChange={(e) => setTenantName(e.target.value)}
                      className="w-full max-w-md text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2.5 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                    <p className="text-xs text-muted-foreground mt-1">This name appears in the sidebar and navbar across all portals</p>
                  </div>

                  {/* Logo Upload */}
                  <div>
                    <label className="text-sm font-medium text-foreground mb-1.5 block">Institute Logo</label>
                    <div className="flex items-center gap-4">
                      <div className="w-20 h-20 rounded-xl border-2 border-dashed border-border bg-background flex items-center justify-center overflow-hidden">
                        {tenantLogoUrl ? (
                          <img src={tenantLogoUrl} alt="Logo" className="w-full h-full object-cover rounded-lg" />
                        ) : (
                          <Image className="w-8 h-8 text-muted-foreground/40" />
                        )}
                      </div>
                      <div>
                        <input type="file" ref={fileInputRef} accept="image/*" onChange={handleLogoUpload} className="hidden" />
                        <button onClick={() => fileInputRef.current?.click()} disabled={uploading}
                          className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium border border-border rounded-lg hover:bg-muted transition-colors text-foreground disabled:opacity-50">
                          {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
                          {uploading ? "Uploading..." : "Upload Logo"}
                        </button>
                        <p className="text-xs text-muted-foreground mt-1">PNG, JPG or SVG. Max 2MB.</p>
                      </div>
                    </div>
                  </div>

                  {/* Primary Color */}
                  <div>
                    <label className="text-sm font-medium text-foreground mb-1.5 block">Primary Color</label>
                    <div className="flex items-center gap-3 flex-wrap">
                      {COLOR_PRESETS.map((c) => (
                        <button key={c} onClick={() => setTenantColor(c)}
                          className={`w-9 h-9 rounded-lg border-2 transition-all ${tenantColor === c ? "border-foreground scale-110" : "border-transparent"}`}
                          style={{ backgroundColor: c }} />
                      ))}
                      <div className="flex items-center gap-2 ml-2">
                        <input type="color" value={tenantColor} onChange={(e) => setTenantColor(e.target.value)}
                          className="w-9 h-9 rounded-lg border border-border cursor-pointer" />
                        <span className="text-xs text-muted-foreground font-mono">{tenantColor}</span>
                      </div>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1.5">Used for branding accents across the platform</p>
                  </div>

                  {/* Preview */}
                  <div className="bg-background rounded-xl border border-border p-4">
                    <p className="text-xs text-muted-foreground mb-3 font-medium uppercase tracking-wider">Preview</p>
                    <div className="flex items-center gap-3">
                      {tenantLogoUrl ? (
                        <img src={tenantLogoUrl} alt="Logo" className="w-10 h-10 rounded-lg object-cover" />
                      ) : (
                        <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ backgroundColor: tenantColor }}>
                          <Building className="w-5 h-5 text-white" />
                        </div>
                      )}
                      <div>
                        <span className="text-sm font-semibold text-foreground">{tenantName || "Institute Name"}</span>
                        <div className="flex items-center gap-1.5 mt-0.5">
                          <div className="w-2 h-2 rounded-full" style={{ backgroundColor: tenantColor }} />
                          <span className="text-xs text-muted-foreground">Primary color</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="flex justify-end mt-6">
                  <button onClick={handleSaveTenant} disabled={saving || !tenantName.trim()}
                    className="inline-flex items-center gap-2 px-4 py-2.5 text-sm text-primary-foreground bg-primary rounded-lg hover:bg-primary/90 transition-colors font-medium disabled:opacity-50">
                    {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                    Save Branding
                  </button>
                </div>
              </div>
            </motion.div>
          )}

          {activeTab === "Institute" && isAdmin && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-card rounded-xl shadow-card p-6">
              <div className="flex items-center gap-3 mb-6">
                <div className="p-2 bg-background rounded-lg"><Globe className="w-4 h-4 text-muted-foreground" /></div>
                <div>
                  <h2 className="text-base font-semibold text-foreground">Institute Settings</h2>
                  <p className="text-xs text-muted-foreground">Configure your institution's contact details — visible across all portals</p>
                </div>
              </div>
              <div className="space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <label className="text-sm text-muted-foreground">Institute Name *</label>
                  <input type="text" value={instituteName} onChange={e => setInstituteName(e.target.value)} className="text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2 w-full sm:w-80 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                </div>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <label className="text-sm text-muted-foreground">Email</label>
                  <input type="email" value={instituteEmail} onChange={e => setInstituteEmail(e.target.value)} placeholder="info@institute.com" className="text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2 w-full sm:w-80 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                </div>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <label className="text-sm text-muted-foreground">Phone</label>
                  <input type="tel" value={institutePhone} onChange={e => setInstitutePhone(e.target.value)} placeholder="+1 234 567 890" className="text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2 w-full sm:w-80 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                </div>
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                  <label className="text-sm text-muted-foreground mt-2">Address</label>
                  <textarea value={instituteAddress} onChange={e => setInstituteAddress(e.target.value)} placeholder="123 Education St, City" rows={3} className="text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2 w-full sm:w-80 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all resize-none" />
                </div>
              </div>
              <div className="flex justify-end mt-6">
                <button onClick={handleSaveInstitute} disabled={saving || !instituteName.trim()} className="inline-flex items-center gap-2 px-4 py-2.5 text-sm text-primary-foreground bg-primary rounded-lg hover:bg-primary/90 transition-colors font-medium disabled:opacity-50">
                  {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
                  Save Institute Settings
                </button>
              </div>
            </motion.div>
          )}

          {(activeTab === "Security" || activeTab === "Notifications") && profileSections
            .filter(s => s.title === activeTab)
            .map((section) => (
              <motion.div key={section.title} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-card rounded-xl shadow-card p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 bg-background rounded-lg"><section.icon className="w-4 h-4 text-muted-foreground" /></div>
                  <div>
                    <h2 className="text-base font-semibold text-foreground">{section.title}</h2>
                    <p className="text-xs text-muted-foreground">{section.description}</p>
                  </div>
                </div>
                <div className="space-y-4">
                  {section.fields.map((field) => (
                    <div key={field.label} className="flex items-center justify-between">
                      <label className="text-sm text-muted-foreground">{field.label}</label>
                      {field.type === "toggle" ? (
                        <div className={`w-10 h-6 rounded-full relative cursor-pointer transition-colors ${field.value === "Enabled" ? "bg-primary" : "bg-muted"}`}>
                          <div className={`absolute top-1 w-4 h-4 rounded-full bg-card shadow-sm transition-transform ${field.value === "Enabled" ? "left-5" : "left-1"}`} />
                        </div>
                      ) : (
                        <input type={field.type} defaultValue={field.value} className="text-sm text-foreground bg-background border border-border rounded-lg px-3 py-2 w-64 outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all" />
                      )}
                    </div>
                  ))}
                </div>
              </motion.div>
            ))}

          {activeTab === "Appearance" && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-card rounded-xl shadow-card p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-background rounded-lg"><Palette className="w-4 h-4 text-muted-foreground" /></div>
                <div>
                  <h2 className="text-base font-semibold text-foreground">Appearance</h2>
                  <p className="text-xs text-muted-foreground">Customize theme and display preferences</p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground">Use the theme toggle in the top navigation to switch between light and dark mode.</p>
            </motion.div>
          )}

          {activeTab === "Data & Privacy" && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-card rounded-xl shadow-card p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-background rounded-lg"><Database className="w-4 h-4 text-muted-foreground" /></div>
                <div>
                  <h2 className="text-base font-semibold text-foreground">Data & Privacy</h2>
                  <p className="text-xs text-muted-foreground">Manage your data and privacy preferences</p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground">Your data is encrypted and stored securely. Contact your administrator for data export requests.</p>
            </motion.div>
          )}
        </div>
      </div>
    </div>
  );
}
