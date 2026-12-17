import { NavLink } from "react-router-dom";
import Logo from "./Logo";

export default function Sidebar({ items, open, onClose, home }) {
  const linkClass = ({ isActive }) =>
    `flex min-h-12 items-center gap-3 rounded-2xl px-4 font-semibold ${isActive ? "bg-lavender text-navy" : "text-slate-100 hover:bg-white/10"}`;
  const nav = (
    <nav className="flex flex-1 flex-col gap-1" aria-label="Primary">
      {items.map((item) => (
        <NavLink key={item.to} to={item.to} end={item.end} className={linkClass} onClick={onClose}>
          <item.icon size={20} aria-hidden="true" />
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
  return (
    <>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-72 flex-col bg-navy px-4 py-6 lg:flex">
        <div className="mb-8 px-2"><Logo to={home} light /></div>
        <p className="mb-6 px-4 text-sm text-teal">Your world, without unnecessary barriers.</p>
        {nav}
      </aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button className="absolute inset-0 bg-navy/60" aria-label="Close menu" onClick={onClose} />
          <aside className="relative flex h-full w-80 max-w-[85%] flex-col bg-navy px-4 py-6">
            <div className="mb-6 flex items-center justify-between">
              <Logo to={home} light />
              <button className="btn btn-ghost min-w-11 text-navy" onClick={onClose}>Close</button>
            </div>
            {nav}
          </aside>
        </div>
      )}
    </>
  );
}
