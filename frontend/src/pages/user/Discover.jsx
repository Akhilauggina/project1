import { useEffect, useState } from "react";
import EmptyState from "../../components/EmptyState";
import InstitutionCard from "../../components/InstitutionCard";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";

const FILTERS = [
  ["", "All"],
  ["hospital", "Hospitals"],
  ["bank", "Banks"],
  ["government", "Government"],
];

export default function Discover() {
  useTitle("Discover");
  const [kind, setKind] = useState("");
  const [query, setQuery] = useState("");
  const [debounced, setDebounced] = useState("");
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(query), 300);
    return () => clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (kind) params.set("kind", kind);
    if (debounced.trim()) params.set("q", debounced.trim());
    setLoading(true);
    api(`/api/institutions?${params.toString()}`)
      .then((data) => { setRows(data); setError(""); })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [kind, debounced]);

  return (
    <div>
      <PageHeader eyebrow="Directory" title="Discover institutions" lede="Every place here is sample data. Open one to see services and recorded facility status." />
      <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-end">
        <div className="flex-1">
          <label className="mb-1 block font-semibold" htmlFor="search">Search</label>
          <input id="search" className="field" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search by name or city" />
        </div>
        <div role="tablist" aria-label="Institution type" className="flex flex-wrap gap-2">
          {FILTERS.map(([value, label]) => (
            <button key={label} role="tab" aria-selected={kind === value} className={`min-h-11 rounded-full px-4 font-semibold ${kind === value ? "bg-navy text-white" : "bg-white text-navy"}`} onClick={() => setKind(value)}>{label}</button>
          ))}
        </div>
      </div>
      {error && <p role="alert" className="mb-4 rounded-2xl bg-rose-50 p-4 text-rose-900">{error}</p>}
      {loading ? <LoadingSkeleton /> : rows.length === 0 ? <EmptyState title="No places match" message="Try another search or filter. The directory only shows institutions stored in the database." /> : (
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {rows.map((institution) => <InstitutionCard key={institution.id} institution={institution} />)}
        </div>
      )}
    </div>
  );
}
