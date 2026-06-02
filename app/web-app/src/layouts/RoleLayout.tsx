import { Outlet } from "react-router-dom";
import { RoleSidebar } from "@/components/RoleSidebar";
import { RoleNavbar } from "@/components/RoleNavbar";

export default function RoleLayout() {
  return (
    <div className="min-h-screen bg-background flex w-full">
      <RoleSidebar />
      <main className="flex-1 flex flex-col h-screen overflow-hidden">
        <RoleNavbar />
        <div className="flex-1 overflow-y-auto p-4 lg:p-8">
          <div className="max-w-7xl mx-auto">
            <Outlet />
          </div>
        </div>
      </main>
    </div>
  );
}
