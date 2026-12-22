import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Brain,
  Building2,
  Camera,
  ClipboardCheck,
  FileSpreadsheet,
  FileText,
  FolderKanban,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  PieChart,
  Settings,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export const APP_TITLE = "HR Analytics Employee Performance and Diversity Dashboard";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, roles: ["super_admin", "company_admin", "hr_manager", "project_manager", "employee"] },
  { to: "/companies", label: "Companies", icon: Building2, roles: ["super_admin", "company_admin"] },
  { to: "/employees", label: "Employees", icon: Users, roles: ["super_admin", "company_admin", "hr_manager", "project_manager", "employee"] },
  { to: "/departments", label: "Departments", icon: Layers, roles: ["super_admin", "company_admin", "hr_manager", "project_manager"] },
  { to: "/projects", label: "Projects", icon: FolderKanban, roles: ["super_admin", "company_admin", "hr_manager", "project_manager"] },
  { to: "/daily-performance", label: "Daily Performance", icon: Activity, roles: ["super_admin", "company_admin", "hr_manager", "project_manager", "employee"] },
  { to: "/camera-analysis", label: "Camera Analysis", icon: Camera, roles: ["super_admin", "company_admin", "project_manager"] },
  { to: "/csv-management", label: "CSV/Excel Management", icon: FileSpreadsheet, roles: ["super_admin", "company_admin", "hr_manager", "project_manager"] },
  { to: "/resume-analysis", label: "Resume Analysis", icon: FileText, roles: ["super_admin", "company_admin", "hr_manager", "employee"] },
  { to: "/recommendations", label: "AI Recommendations", icon: Brain, roles: ["super_admin", "company_admin", "hr_manager", "employee"] },
  { to: "/diversity", label: "Diversity Dashboard", icon: PieChart, roles: ["super_admin", "company_admin", "hr_manager"] },
  { to: "/reports", label: "Performance Reports", icon: BarChart3, roles: ["super_admin", "company_admin", "hr_manager", "project_manager"] },
  { to: "/training", label: "Training Management", icon: GraduationCap, roles: ["super_admin", "company_admin", "hr_manager", "employee"] },
  { to: "/hr-reviews", label: "HR Reviews", icon: ClipboardCheck, roles: ["super_admin", "company_admin", "hr_manager", "employee"] },
  { to: "/settings", label: "Settings", icon: Settings, roles: ["super_admin", "company_admin", "hr_manager"] },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);

  const allowedItems = NAV_ITEMS.filter((n) => user && n.roles.includes(user.role));

  return (
    <div className="app-shell">
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="sidebar-brand">
          <span>Enterprise Workforce AI</span>
          <h1>{APP_TITLE}</h1>
        </div>
        <nav className="sidebar-nav">
          {allowedItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setOpen(false)}
                className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
              >
                <Icon size={16} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </aside>
      <div className="main-area">
        <header className="topbar">
          <div className="flex-row">
            <button className="btn btn-secondary btn-sm menu-toggle" onClick={() => setOpen(!open)}>
              <Menu size={16} />
            </button>
            <div className="topbar-title">{APP_TITLE}</div>
          </div>
          <div className="flex-row">
            <span className="badge badge-info">{user?.role.replace("_", " ").toUpperCase()}</span>
            <span style={{ fontSize: 13, fontWeight: 500 }}>{user?.full_name}</span>
            <button className="btn btn-secondary btn-sm" onClick={logout}>
              <LogOut size={14} /> Logout
            </button>
          </div>
        </header>
        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}
