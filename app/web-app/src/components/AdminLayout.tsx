import React from "react";
import { Outlet } from "react-router-dom";
import { AppSidebar } from "./AppSidebar";
import { AppHeader } from "./AppHeader";

export function AdminLayout() {
  return (
    <div className="min-h-screen bg-background flex w-full">
      <AppSidebar />
      <main className="flex-1 flex flex-col h-screen overflow-hidden">
        <AppHeader />
        <div className="flex-1 overflow-y-auto p-8">
          <div className="max-w-7xl mx-auto">
            <Outlet />
          </div>
        </div>
      </main>
    </div>
  );
}
