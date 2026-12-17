import { useEffect, useRef } from "react";

export default function Modal({ open, title, onClose, children, labelledBy }) {
  const ref = useRef(null);
  useEffect(() => {
    if (!open) return undefined;
    const previous = document.activeElement;
    const node = ref.current;
    const focusable = node?.querySelector("button, input, select, textarea, [href]");
    focusable?.focus();
    const onKey = (event) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      previous?.focus?.();
    };
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center p-4 sm:items-center">
      <button className="absolute inset-0 bg-navy/50" aria-label="Close dialog" onClick={onClose} />
      <div ref={ref} role="dialog" aria-modal="true" aria-labelledby={labelledBy || "dialog-title"} className="card relative z-10 max-h-[90vh] w-full max-w-xl overflow-auto p-6">
        <div className="mb-4 flex items-start justify-between gap-4">
          <h2 id={labelledBy || "dialog-title"} className="font-display text-3xl text-navy">{title}</h2>
          <button className="btn btn-ghost min-w-11" onClick={onClose}>Close</button>
        </div>
        {children}
      </div>
    </div>
  );
}
