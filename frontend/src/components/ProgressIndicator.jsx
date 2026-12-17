export default function ProgressIndicator({ completed = 0, total = 0, label = "Journey progress" }) {
  const fraction = total ? Math.round((completed / total) * 100) : 0;
  return (
    <div>
      <div className="mb-2 flex items-center justify-between gap-3">
        <p className="font-semibold text-navy">{label}</p>
        <p>{completed} of {total} steps</p>
      </div>
      <div className="h-3 overflow-hidden rounded-full bg-slate-200" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={completed} aria-label={label}>
        <div className="h-full rounded-full bg-teal-deep" style={{ width: `${fraction}%` }} />
      </div>
    </div>
  );
}
