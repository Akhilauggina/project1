import { useState } from "react";
import { Outlet } from "react-router-dom";
import { ClipboardList, LayoutDashboard, Siren, TriangleAlert } from "lucide-react";
import Sidebar from "../components/Sidebar";
import Topbar from "../components/Topbar";

const ITEMS = [
  { to: "/staff", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/staff/assistance", label: "Assistance", icon: ClipboardList },
  { to: "/staff/facilities", label: "Facility status", icon: Siren },
  { to: "/staff/reports", label: "Reports", icon: TriangleAlert },
];

export default function StaffLayout() {
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-screen">
      <a className="skip-link" href="#main">Skip to main content</a>
      <Sidebar items={ITEMS} open={open} onClose={() => setOpen(false)} home="/staff" />
      <div className="lg:pl-72">
        <Topbar title="Staff desk" onMenu={() => setOpen(true)} />
        <main id="main" className="mx-auto max-w-page px-4 py-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
