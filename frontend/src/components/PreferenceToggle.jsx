export default function PreferenceToggle({ name, label, hint, value, options, onChange }) {
  return (
    <fieldset className="card p-5">
      <legend className="font-display text-2xl text-navy">{label}</legend>
      {hint && <p className="mt-1 text-slate-700">{hint}</p>}
      <div className="mt-4 flex flex-wrap gap-2" role="radiogroup" aria-label={label}>
        {options.map((option) => {
          const selected = value === option.value;
          return (
            <label key={option.value} className={`min-h-11 cursor-pointer rounded-full px-4 py-2 font-semibold ${selected ? "bg-navy text-white" : "bg-slate-100 text-navy"}`}>
              <input className="sr-only" type="radio" name={name} value={option.value} checked={selected} onChange={() => onChange(option.value)} />
              {option.label}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
