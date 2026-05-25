import { useState } from "react";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { Menu, Shield } from "lucide-react";
import { isAuthenticated } from "./lib/api";
import Sidebar from "./components/Sidebar";
import Dashboard from "./pages/Dashboard";
import UploadPage from "./pages/Upload";
import AnalysisPage from "./pages/Analysis";
import Reports from "./pages/Reports";
import LoginPage from "./pages/Login";
import WorkflowPage from "./pages/Workflow";

function ProtectedLayout() {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const location = useLocation();

  if (!isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }

  // Close drawer on route change (in case it didn't get closed by link click)
  // (left implicit: we close via onClose passed to Sidebar)

  return (
    <div className="flex min-h-screen bg-[#020817] bg-ambient">
      <Sidebar open={drawerOpen} onClose={() => setDrawerOpen(false)} />

      <div className="flex-1 flex flex-col min-w-0 relative z-10">
        {/* Mobile top bar — only visible on small screens */}
        <header className="md:hidden sticky top-0 z-20 flex items-center justify-between px-4 py-3 border-b border-indigo-500/[0.08] bg-[#020817]/90 backdrop-blur-xl">
          <button
            onClick={() => setDrawerOpen(true)}
            className="text-indigo-300/70 hover:text-indigo-200 p-1.5 -ml-1.5"
            aria-label="Open menu"
          >
            <Menu className="w-5 h-5" />
          </button>
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-md bg-gradient-to-br from-indigo-500 to-fuchsia-600 flex items-center justify-center">
              <Shield className="text-white w-3 h-3" />
            </div>
            <span className="text-xs font-bold tracking-wide text-white">RECONWARE</span>
          </div>
          <div className="w-7" /> {/* spacer to balance the hamburger */}
        </header>

        <main className="flex-1 overflow-y-auto" key={location.pathname}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<UploadPage />} />
            <Route path="/analysis/:id" element={<AnalysisPage />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/workflow" element={<WorkflowPage />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/*" element={<ProtectedLayout />} />
      </Routes>
    </BrowserRouter>
  );
}
