export default function EmptyState({ title, message, action }) {
  return (
    <div className="card flex flex-col items-start gap-4 p-8">
      <svg width="96" height="64" viewBox="0 0 96 64" aria-hidden="true">
        <rect x="4" y="18" width="88" height="36" rx="12" fill="#E9E5FF" />
        <path d="M12 40c12-14 18-14 30-8s16 6 42-10" fill="none" stroke="#0F766E" strokeWidth="3" strokeLinecap="round" />
        <circle cx="78" cy="22" r="4" fill="#111827" />
      </svg>
      <h2 className="font-display text-3xl text-navy">{title}</h2>
      <p className="max-w-xl text-lg text-slate-700">{message}</p>
      {action}
    </div>
  );
}
