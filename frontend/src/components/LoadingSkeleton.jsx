export default function LoadingSkeleton({ lines = 3 }) {
  return (
    <div className="card space-y-4 p-6" aria-busy="true" aria-live="polite">
      <p className="font-semibold text-teal-ink">Loading</p>
      {Array.from({ length: lines }).map((_, index) => (
        <div key={index} className="h-6 rounded-full bg-slate-100" style={{ width: `${90 - index * 12}%` }} />
      ))}
    </div>
  );
}
