import { NavLink } from "react-router-dom";

export default function MobileNav({ items, onMore }) {
  return (
    <nav className="fixed inset-x-0 bottom-0 z-30 border-t border-slate-200 bg-white px-2 py-2 lg:hidden" aria-label="Mobile">
      <ul className="grid grid-cols-4 gap-1">
        {items.map((item) => (
          <li key={item.to || item.label}>
            {item.action ? (
              <button className="flex min-h-14 w-full flex-col items-center justify-center rounded-2xl text-sm font-semibold text-navy" onClick={item.action}>
                <item.icon size={20} aria-hidden="true" />
                {item.label}
              </button>
            ) : (
              <NavLink to={item.to} end={item.end} className={({ isActive }) => `flex min-h-14 flex-col items-center justify-center rounded-2xl text-sm font-semibold ${isActive ? "bg-lavender text-navy" : "text-navy"}`}>
                <item.icon size={20} aria-hidden="true" />
                {item.label}
              </NavLink>
            )}
          </li>
        ))}
        {onMore && (
          <li>
            <button className="flex min-h-14 w-full flex-col items-center justify-center rounded-2xl text-sm font-semibold text-navy" onClick={onMore}>
              Menu
            </button>
          </li>
        )}
      </ul>
    </nav>
  );
}
