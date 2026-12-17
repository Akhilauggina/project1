import { Menu } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Topbar({ title, onMenu }) {
  const { user, logout } = useAuth();
  return (
    <header className="sticky top-0 z-20 flex min-h-16 items-center justify-between gap-3 border-b border-slate-200 bg-paper/95 px-4 py-3 lg:px-8">
      <div className="flex items-center gap-3">
        <button className="btn btn-ghost min-w-11 px-3 lg:hidden" onClick={onMenu} aria-label="Open menu">
          <Menu size={20} aria-hidden="true" />
          Menu
        </button>
        <p className="font-semibold text-navy">{title}</p>
      </div>
      <div className="flex items-center gap-3">
        <p className="hidden text-right sm:block">
          <span className="block font-semibold text-navy">{user?.full_name}</span>
          <span className="block text-slate-600 capitalize">{user?.role}</span>
        </p>
        <button className="btn btn-ghost" onClick={logout}>Sign out</button>
      </div>
    </header>
  );
}
