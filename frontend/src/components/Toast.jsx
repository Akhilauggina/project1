export default function Toast({ toasts, onDismiss }) {
  return (
    <div className="fixed bottom-24 right-4 z-50 flex w-[min(24rem,calc(100%-2rem))] flex-col gap-3" aria-live="polite">
      {toasts.map((toast) => (
        <div key={toast.id} className={`card flex items-start justify-between gap-3 p-4 ${toast.tone === "error" ? "border border-rose-200" : "border border-teal-mist"}`}>
          <p>{toast.message}</p>
          <button className="min-h-11 min-w-11 rounded-full text-sm font-semibold" onClick={() => onDismiss(toast.id)} aria-label="Dismiss notification">
            Close
          </button>
        </div>
      ))}
    </div>
  );
}
