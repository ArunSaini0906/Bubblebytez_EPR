import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  LayoutDashboard, Users, GraduationCap, Wallet, BookOpen,
  Settings, ChevronLeft, ChevronRight, BarChart3, UserCog,
  Library, Bus
} from "lucide-react";
import { BrandLogo } from "./BrandLogo";

const navItems = [
  { title: "Dashboard", url: "/", icon: LayoutDashboard },
  { title: "Students", url: "/students", icon: Users },
  { title: "Teachers", url: "/teachers", icon: GraduationCap },
  { title: "Staff", url: "/staff", icon: UserCog },
  { title: "Finance", url: "/finance", icon: Wallet },
  { title: "Academics", url: "/academics", icon: BookOpen },
  { title: "Library", url: "/library", icon: Library },
  { title: "Transport", url: "/transport", icon: Bus },
  { title: "Analytics", url: "/analytics", icon: BarChart3 },
  { title: "Settings", url: "/settings", icon: Settings },
];

export function AppSidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();

  return (
    <aside
      className={`${
        collapsed ? "w-16" : "w-64"
      } bg-card shadow-sidebar flex flex-col z-10 relative transition-all duration-300 ease-[cubic-bezier(0.25,0.1,0.25,1)] shrink-0`}
    >
      {/* Logo */}
      <div className="h-16 flex items-center px-4 shadow-border-bottom">
        <BrandLogo showText={!collapsed} imageClassName="h-8 w-8 rounded-lg" />
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-2 py-6 space-y-1">
        {navItems.map((item) => {
          const isActive = location.pathname === item.url;
          return (
            <Link
              key={item.title}
              to={item.url}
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

      {/* Collapse Toggle */}
      <div className="p-2">
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="w-full flex items-center justify-center p-2 text-muted-foreground hover:text-foreground hover:bg-surface-hover rounded-lg transition-colors"
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* User Info */}
      <div className="p-3 shadow-border-bottom" style={{ boxShadow: "0 -1px 0 rgba(0,0,0,0.04)" }}>
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
            <span className="text-sm font-semibold text-primary">DM</span>
          </div>
          {!collapsed && (
            <div className="flex flex-col min-w-0">
              <span className="text-sm font-medium leading-none text-foreground truncate">David Miller</span>
              <span className="text-xs text-muted-foreground mt-1">Super Admin</span>
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
