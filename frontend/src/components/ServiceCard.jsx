export default function ServiceCard({ service, selected, onSelect }) {
  const body = (
    <>
      <h3 className="font-display text-2xl text-navy">{service.name}</h3>
      <p className="mt-2 text-slate-700">{service.summary}</p>
      <p className="mt-3 font-semibold text-teal-ink">{service.steps?.length || 0} recorded steps</p>
    </>
  );
  if (!onSelect) return <article className="card p-5">{body}</article>;
  return (
    <button type="button" onClick={() => onSelect(service)} aria-pressed={selected} className={`card w-full p-5 text-left ${selected ? "ring-2 ring-teal-ink" : ""}`}>
      {body}
    </button>
  );
}
