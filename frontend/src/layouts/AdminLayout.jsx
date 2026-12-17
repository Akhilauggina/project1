import { useState } from "react";
import { Outlet } from "react-router-dom";
import { BarChart3, Building2, Layers, MapPinned, QrCode, Siren, SquareStack, Wrench } from "lucide-react";
import Sidebar from "../components/Sidebar";
import Topbar from "../components/Topbar";

const ITEMS = [
  { to: "/admin", label: "Analytics", icon: BarChart3, end: true },
  { to: "/admin/institutions", label: "Institutions", icon: Building2 },
  { to: "/admin/buildings", label: "Buildings", icon: Layers },
  { to: "/admin/services", label: "Services", icon: SquareStack },
  { to: "/admin/locations", label: "Locations", icon: MapPinned },
  { to: "/admin/facilities", label: "Facilities", icon: Siren },
  { to: "/admin/checkpoints", label: "QR checkpoints", icon: QrCode },
  { to: "/admin/reports", label: "Reports", icon: Wrench },
];

export default function AdminLayout() {
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-screen">
      <a className="skip-link" href="#main">Skip to main content</a>
      <Sidebar items={ITEMS} open={open} onClose={() => setOpen(false)} home="/admin" />
      <div className="lg:pl-72">
        <Topbar title="Institution studio" onMenu={() => setOpen(true)} />
        <main id="main" className="mx-auto max-w-page px-4 py-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
