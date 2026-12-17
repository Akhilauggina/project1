import { useState } from "react";
import { Outlet } from "react-router-dom";
import { Bell, Compass, HandHelping, House, Map, Route, UserRound } from "lucide-react";
import Sidebar from "../components/Sidebar";
import Topbar from "../components/Topbar";
import MobileNav from "../components/MobileNav";

const ITEMS = [
  { to: "/app", label: "Dashboard", icon: House, end: true },
  { to: "/app/discover", label: "Discover", icon: Compass },
  { to: "/app/plan", label: "Plan", icon: Map },
  { to: "/app/journeys", label: "Journeys", icon: Route },
  { to: "/app/notifications", label: "Notifications", icon: Bell },
  { to: "/app/assistance", label: "Assistance", icon: HandHelping },
  { to: "/app/profile", label: "Profile", icon: UserRound },
];

export default function UserLayout() {
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-screen">
      <a className="skip-link" href="#main">Skip to main content</a>
      <Sidebar items={ITEMS} open={open} onClose={() => setOpen(false)} home="/app" />
      <div className="lg:pl-72">
        <Topbar title="Your journey" onMenu={() => setOpen(true)} />
        <main id="main" className="mx-auto max-w-page px-4 py-6 pb-28 lg:px-8 lg:pb-12">
          <Outlet />
        </main>
      </div>
      <MobileNav
        items={[
          { to: "/app", label: "Home", icon: House, end: true },
          { to: "/app/discover", label: "Discover", icon: Compass },
          { to: "/app/journeys", label: "Journeys", icon: Route },
        ]}
        onMore={() => setOpen(true)}
      />
    </div>
  );
}
