import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  LayoutDashboard, Users, GraduationCap, Wallet, BookOpen,
  Settings, ChevronLeft, ChevronRight, BarChart3, UserCog,
  Library, Bus, ClipboardList, FileText, Calendar, Bell,
  CreditCard, Receipt, PieChart, AlertTriangle, Package,
  LogOut, Menu, X, MessageCircle, ShieldCheck, BriefcaseBusiness,
  UserRoundCheck, Building2, Landmark
} from "lucide-react";
import { useAuthStore } from "@/store/authStore";
import type { UserRole } from "@/store/authStore";
import { useTenant } from "@/hooks/useTenant";
import { BrandLogo } from "@/components/BrandLogo";

type NavItem = { title: string; url: string; icon: React.ElementType };

const adminNavItems: NavItem[] = [
  { title: "Dashboard", url: "/admin", icon: LayoutDashboard },
  { title: "Students", url: "/admin/students", icon: Users },
  { title: "Teachers", url: "/admin/teachers", icon: GraduationCap },
  { title: "Staff", url: "/admin/staff", icon: UserCog },
  { title: "Finance", url: "/admin/finance", icon: Wallet },
  { title: "Liabilities", url: "/admin/liabilities", icon: AlertTriangle },
  { title: "Library", url: "/admin/library", icon: Library },
  { title: "Transport", url: "/admin/transport", icon: Bus },
  { title: "Analytics", url: "/admin/analytics", icon: BarChart3 },
  { title: "Settings", url: "/admin/settings", icon: Settings },
  { title: "Billing", url: "/admin/billing", icon: CreditCard },
  { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
];

const superAdminNavItems: NavItem[] = [
  { title: "Institute Portal", url: "/super-admin/institutes", icon: Building2 },
];

const navByRole: Record<UserRole, NavItem[]> = {
  SUPER_ADMIN: superAdminNavItems,
  ADMIN: adminNavItems,
  PRINCIPAL: [
    { title: "Dashboard", url: "/principal", icon: Landmark },
    { title: "Students", url: "/admin/students", icon: Users },
    { title: "Teachers", url: "/admin/teachers", icon: GraduationCap },
    { title: "Analytics", url: "/admin/analytics", icon: BarChart3 },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  MANAGEMENT: [
    { title: "Dashboard", url: "/management", icon: Building2 },
    { title: "Analytics", url: "/admin/analytics", icon: BarChart3 },
    { title: "Finance", url: "/admin/finance/reports", icon: Wallet },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  TEACHER: [
    { title: "Dashboard", url: "/teacher", icon: LayoutDashboard },
    { title: "My Classes", url: "/teacher/classes", icon: BookOpen },
    { title: "Attendance", url: "/teacher/attendance", icon: ClipboardList },
    { title: "Assignments", url: "/teacher/assignments", icon: FileText },
    { title: "Students", url: "/teacher/students", icon: Users },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  ACCOUNTANT: [
    { title: "Dashboard", url: "/accountant", icon: BriefcaseBusiness },
    { title: "Finance", url: "/admin/finance", icon: Wallet },
    { title: "Fees", url: "/admin/finance/fees", icon: Receipt },
    { title: "Payroll", url: "/admin/finance/salaries", icon: CreditCard },
    { title: "Reports", url: "/admin/finance/reports", icon: PieChart },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  HR: [
    { title: "Dashboard", url: "/hr", icon: UserRoundCheck },
    { title: "Staff", url: "/admin/staff", icon: UserCog },
    { title: "Reports", url: "/staff/reports", icon: PieChart },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  STUDENT: [
    { title: "Dashboard", url: "/student", icon: LayoutDashboard },
    { title: "Attendance", url: "/student/attendance", icon: ClipboardList },
    { title: "Homework", url: "/student/homework", icon: FileText },
    { title: "Exams", url: "/student/exams", icon: BookOpen },
    { title: "Results", url: "/student/results", icon: BarChart3 },
    { title: "Timetable", url: "/student/timetable", icon: Calendar },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  STAFF: [
    { title: "Dashboard", url: "/staff", icon: LayoutDashboard },
    { title: "Transport", url: "/staff/transport", icon: Bus },
    { title: "Logistics", url: "/staff/logistics", icon: Package },
    { title: "Reports", url: "/staff/reports", icon: PieChart },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  TRANSPORT_MANAGER: [
    { title: "Dashboard", url: "/transport-manager", icon: Bus },
    { title: "Transport", url: "/admin/transport", icon: Bus },
    { title: "Reports", url: "/staff/reports", icon: PieChart },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  BUS_OPERATOR: [
    { title: "Transport", url: "/staff/transport", icon: Bus },
    { title: "Reports", url: "/staff/reports", icon: PieChart },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  PARENT: [
    { title: "Dashboard", url: "/parent", icon: LayoutDashboard },
    { title: "Attendance", url: "/parent/attendance", icon: ClipboardList },
    { title: "Fee Payment", url: "/parent/fees", icon: CreditCard },
    { title: "Exam Results", url: "/parent/results", icon: BarChart3 },
    { title: "Notifications", url: "/parent/notifications", icon: Bell },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  LIBRARIAN: [
    { title: "Dashboard", url: "/librarian", icon: Library },
    { title: "Library", url: "/admin/library", icon: Library },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
  SECURITY_GUARD: [
    { title: "Dashboard", url: "/security", icon: ShieldCheck },
    { title: "Tasks", url: "/staff/logistics", icon: Package },
    { title: "Chatbot", url: "/chatbot", icon: MessageCircle },
  ],
};

export function RoleSidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const { user, logout } = useAuthStore();

  const { tenantName, tenantLogo, plan } = useTenant();

  if (!user) return null;
  const items = navByRole[user.role];
  const isSuperAdmin = user.role === "SUPER_ADMIN";
  const portalName = isSuperAdmin ? "Bubblebytez Platform" : tenantName;
  const portalPlan = isSuperAdmin ? null : plan;
  const roleLabel = user.role.toLowerCase().replace(/_/g, " ");
  const initials = user.name.split(" ").map((n) => n[0]).join("").slice(0, 2);

  const sidebarContent = (
    <>
      {/* Logo & Institute Name */}
      <div className="h-16 flex items-center px-4 shadow-border-bottom">
        {!isSuperAdmin && tenantLogo ? (
          <img src={tenantLogo} alt={portalName} className="w-8 h-8 rounded-lg object-cover shrink-0" />
        ) : (
          <BrandLogo showText={false} imageClassName="h-8 w-8 rounded-lg" />
        )}
        {!collapsed && (
          <div className="flex flex-col ml-3 min-w-0">
            <span className="font-semibold tracking-tight text-[15px] leading-tight text-foreground truncate">
              {portalName}
            </span>
            <div className="flex items-center gap-1.5">
              <span className="text-[10px] text-muted-foreground capitalize">{roleLabel} Portal</span>
              {portalPlan && (
                <span className="text-[9px] px-1.5 py-0.5 rounded bg-primary/10 text-primary font-medium uppercase">{portalPlan}</span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-2 py-6 space-y-1 overflow-y-auto">
        {items.map((item) => {
          const isActive = location.pathname === item.url;
          return (
            <Link
              key={item.title}
              to={item.url}
              onClick={() => setMobileOpen(false)}
              className={`w-full flex items-center px-3 py-2.5 text-sm rounded-lg transition-colors duration-150 ${
                isActive
                  ? "bg-surface-active text-primary font-medium"
                  : "text-muted-foreground hover:bg-surface-hover hover:text-foreground"
              }`}
            >
              <item.icon className="w-5 h-5 shrink-0" />
              {!collapsed && <span className="ml-3">{item.title}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Collapse Toggle - desktop only */}
      <div className="p-2 hidden lg:block">
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="w-full flex items-center justify-center p-2 text-muted-foreground hover:text-foreground hover:bg-surface-hover rounded-lg transition-colors"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* User + Logout */}
      <div className="p-3" style={{ boxShadow: "0 -1px 0 hsl(var(--border))" }}>
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
            <span className="text-sm font-semibold text-primary">{initials}</span>
          </div>
          {!collapsed && (
            <div className="flex flex-col min-w-0 flex-1">
              <span className="text-sm font-medium leading-none text-foreground truncate">{user.name}</span>
              <span className="text-xs text-muted-foreground mt-1">{user.role}</span>
            </div>
          )}
          {!collapsed && (
            <button onClick={logout} className="p-1.5 text-muted-foreground hover:text-destructive rounded transition-colors" title="Logout">
              <LogOut className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>
    </>
  );

  return (
    <>
      {/* Mobile toggle */}
      <button
        onClick={() => setMobileOpen(true)}
        className="lg:hidden fixed top-4 left-4 z-50 p-2 bg-card rounded-lg shadow-card text-foreground"
      >
        <Menu className="w-5 h-5" />
      </button>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 bg-foreground/20 z-40 lg:hidden" onClick={() => setMobileOpen(false)}>
          <aside
            className="w-64 bg-card h-full flex flex-col shadow-lg"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute top-4 right-4 p-1 text-muted-foreground"
            >
              <X className="w-5 h-5" />
            </button>
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Desktop sidebar */}
      <aside
        className={`${
          collapsed ? "w-16" : "w-64"
        } bg-card shadow-sidebar hidden lg:flex flex-col z-10 relative transition-all duration-300 shrink-0`}
      >
        {sidebarContent}
      </aside>
    </>
  );
}
