"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { useMemo } from "react";
import {
  LayoutDashboard, Upload, UserPlus, Users, Star, Clock,
  CheckCircle, XCircle, BarChart3, Settings, Menu, X, Bell,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useUIStore } from "@/store/authStore";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/upload", label: "Upload Resume", icon: Upload },
  { href: "/manual-entry", label: "Manual Entry", icon: UserPlus },
  { href: "/candidates", label: "All Candidates", icon: Users },
  { href: "/reminders", label: "Reminders", icon: Bell },
  { href: "/candidates?status=interested", label: "Interested", icon: Star },
  { href: "/reports", label: "Reports", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { sidebarOpen, toggleSidebar } = useUIStore();

  const isActive = useMemo(() => {
    const statusFilter = searchParams.get("status");
    return (href: string) => {
      const [base, qs] = href.split("?");
      if (!qs) return pathname === base;
      const param = new URLSearchParams(qs);
      const key = param.keys().next().value as string;
      return pathname === base && statusFilter === param.get(key);
    };
  }, [pathname, searchParams]);

  return (
    <>
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 bg-black/20 lg:hidden" onClick={toggleSidebar} />
      )}
      <aside
        className={cn(
          "fixed left-0 top-0 z-50 flex h-full w-64 flex-col border-r bg-white transition-transform duration-200 lg:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b px-6">
          <Link href="/dashboard" className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-white font-bold text-xs">
              WR
            </div>
            <span className="font-semibold text-gray-900">WiseRecruitment</span>
          </Link>
          <button onClick={toggleSidebar} className="lg:hidden" type="button">
            <X className="h-5 w-5 text-gray-500" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-4">
          {navItems.map((item) => {
            const active = isActive(item.href);
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                  active
                    ? "bg-primary/10 text-primary"
                    : "text-gray-600 hover:bg-gray-50 hover:text-gray-900"
                )}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t p-4">
          <p className="text-xs text-muted-foreground">WiseRecruitment</p>
          <p className="text-xs text-muted-foreground">AI Hiring Platform</p>
        </div>
      </aside>
    </>
  );
}

export function SidebarToggle() {
  const { toggleSidebar } = useUIStore();
  return (
    <button onClick={toggleSidebar} className="lg:hidden" type="button">
      <Menu className="h-5 w-5" />
    </button>
  );
}