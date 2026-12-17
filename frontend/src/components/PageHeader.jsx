export default function PageHeader({ eyebrow, title, lede, actions }) {
  return (
    <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-3xl">
        {eyebrow && <p className="eyebrow mb-1">{eyebrow}</p>}
        <h1 className="font-display text-4xl text-navy md:text-5xl">{title}</h1>
        {lede && <p className="mt-3 text-lg text-slate-700">{lede}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
    </header>
  );
}
