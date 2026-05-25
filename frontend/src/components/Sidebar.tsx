import { NavLink } from "react-router-dom";
import { LayoutDashboard, Microscope, Workflow as WorkflowIcon, History, Shield, LogOut, X } from "lucide-react";
import clsx from "clsx";
import { logout, getStoredUser } from "../lib/api";

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/upload", label: "New Analysis", icon: Microscope },
  { to: "/reports", label: "Reports", icon: History },
  { to: "/workflow", label: "Workflow", icon: WorkflowIcon },
];

interface SidebarProps {
  /** Mobile drawer open state. On md+ the sidebar is always visible. */
  open?: boolean;
  /** Callback when the user dismisses the drawer (link click / backdrop click). */
  onClose?: () => void;
}

export default function Sidebar({ open = false, onClose }: SidebarProps) {
  const user = getStoredUser();

  return (
    <>
      {/* Backdrop — only on mobile when drawer is open */}
      {open && (
        <div
          className="fixed inset-0 bg-black/50 backdrop-blur-sm z-30 md:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={clsx(
          // Mobile: fixed off-canvas drawer
          "fixed inset-y-0 left-0 z-40 w-64 transform transition-transform duration-300 md:transform-none",
          // Desktop: in-flow, static
          "md:relative md:w-60 md:shrink-0 md:z-auto",
          // Common chrome
          "flex flex-col min-h-screen border-r border-indigo-500/[0.08] bg-[#020817]/95 backdrop-blur-xl",
          open ? "translate-x-0" : "-translate-x-full md:translate-x-0",
        )}
      >
        {/* Logo + close button (mobile) */}
        <div className="px-5 py-6 border-b border-indigo-500/[0.08] flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-fuchsia-600 flex items-center justify-center shadow-glow-sm">
              <Shield className="text-white w-4 h-4" />
            </div>
            <div>
              <span className="text-sm font-bold tracking-wide text-white">RECONWARE</span>
              <p className="text-[9px] text-indigo-400/60 font-medium tracking-[0.2em]">MALWARE ANALYSIS</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="md:hidden text-indigo-300/50 hover:text-indigo-200 p-1"
            aria-label="Close menu"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-5 space-y-1">
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              onClick={onClose}
              className={({ isActive }) =>
                clsx(
                  "flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200",
                  isActive
                    ? "bg-indigo-500/[0.12] text-indigo-300 shadow-glow-sm border border-indigo-500/20"
                    : "text-gray-400 hover:text-indigo-200 hover:bg-indigo-500/[0.06] border border-transparent"
                )
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* User + Logout */}
        <div className="px-4 py-4 border-t border-indigo-500/[0.08] space-y-3">
          {user && (
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="w-6 h-6 rounded-full bg-indigo-500/20 flex items-center justify-center">
                  <span className="text-[10px] font-bold text-indigo-300">
                    {user.username[0].toUpperCase()}
                  </span>
                </div>
                <span className="text-xs text-gray-400 font-medium">{user.username}</span>
              </div>
              <button
                onClick={logout}
                className="text-gray-500 hover:text-red-400 transition-colors p-1"
                title="Sign out"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
          <p className="text-[10px] text-indigo-400/20 font-medium">v1.0.0 &middot; AI Security Platform</p>
        </div>
      </aside>
    </>
  );
}
