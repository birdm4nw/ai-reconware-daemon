import { NavLink } from "react-router-dom";
import { LayoutDashboard, Upload, History, Shield, LogOut } from "lucide-react";
import clsx from "clsx";
import { logout, getStoredUser } from "../lib/api";

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/upload", label: "Upload", icon: Upload },
  { to: "/reports", label: "Reports", icon: History },
];

export default function Sidebar() {
  const user = getStoredUser();

  return (
    <aside className="w-60 shrink-0 flex flex-col min-h-screen border-r border-indigo-500/[0.08] bg-[#020817]/90 backdrop-blur-xl">
      {/* Logo */}
      <div className="px-5 py-6 border-b border-indigo-500/[0.08]">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-fuchsia-600 flex items-center justify-center shadow-glow-sm">
            <Shield className="text-white w-4 h-4" />
          </div>
          <div>
            <span className="text-sm font-bold tracking-wide text-white">RECONWARE</span>
            <p className="text-[9px] text-indigo-400/60 font-medium tracking-[0.2em]">MALWARE ANALYSIS</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-5 space-y-1">
        {nav.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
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
        <p className="text-[10px] text-indigo-400/20 font-medium">v1.0.0 &middot; AI Course Project</p>
      </div>
    </aside>
  );
}
