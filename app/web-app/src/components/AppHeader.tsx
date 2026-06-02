import React from "react";
import { Search, Bell } from "lucide-react";

export function AppHeader() {
  return (
    <header className="h-16 bg-card/80 backdrop-blur-md shadow-border-bottom flex items-center justify-between px-8 z-10 shrink-0">
      <div className="flex items-center bg-muted rounded-lg px-3 py-1.5 w-96 focus-within:ring-2 focus-within:ring-primary/20 transition-shadow">
        <Search className="w-4 h-4 text-muted-foreground" />
        <input
          type="text"
          placeholder="Search students, IDs, or transactions..."
          className="bg-transparent border-none outline-none text-sm ml-2 w-full placeholder:text-muted-foreground/60"
        />
      </div>
      <button className="relative p-2 text-muted-foreground hover:text-foreground transition-colors rounded-full hover:bg-surface-hover">
        <Bell className="w-5 h-5" />
        <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-destructive rounded-full outline outline-2 outline-card"></span>
      </button>
    </header>
  );
}
