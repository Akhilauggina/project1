import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";

export default function BuildingsAdmin() {
  useTitle("Buildings");
  const toast = useToast();
  const [rows, setRows] = useState(null);
  const [institutions, setInstitutions] = useState([]);
  const [form, setForm] = useState({ institution_id: "", name: "", code: "", summary: "" });
  const [error, setError] = useState("");

  const load = async () => {
    const list = await api("/api/institutions");
    setInstitutions(list);
    const details = await Promise.all(list.map((item) => api(`/api/institutions/${item.id}`)));
    setRows(details.flatMap((detail) => detail.buildings.map((building) => ({ ...building, institution_name: detail.name, institution_id: detail.id }))));
    if (!form.institution_id && list[0]) setForm((current) => ({ ...current, institution_id: list[0].id }));
  };
  useEffect(() => { load().catch((err) => setError(err.message)); }, []);

  const create = async (event) => {
    event.preventDefault();
    if (form.name.trim().length < 2 || form.code.trim().length < 2) {
      setError("Building name and code are required.");
      return;
    }
    try {
      await api("/api/admin/buildings", { method: "POST", body: { ...form, institution_id: Number(form.institution_id) } });
      toast.push("Building added.");
      setForm({ ...form, name: "", code: "", summary: "" });
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (error && !rows) return <p role="alert">{error}</p>;
  if (!rows) return <LoadingSkeleton />;
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <div className="space-y-3 lg:col-span-7">
        <PageHeader title="Buildings" lede="Open a building to edit floors, locations, and connections." />
        {rows.map((row) => (
          <article key={row.id} className="card flex items-center justify-between gap-3 p-5">
            <div>
              <h2 className="font-display text-2xl text-navy">{row.name}</h2>
              <p>{row.institution_name} · {row.floors.length} floors</p>
            </div>
            <Link className="btn btn-primary" to={`/admin/buildings/${row.id}`}>Edit layout</Link>
          </article>
        ))}
      </div>
      <form className="card h-fit space-y-3 p-5 lg:col-span-5" onSubmit={create}>
        <h2 className="font-display text-2xl text-navy">Add a building</h2>
        {error && <p role="alert" className="text-rose-800">{error}</p>}
        <label className="font-semibold" htmlFor="inst">Institution</label>
        <select id="inst" className="field" value={form.institution_id} onChange={(event) => setForm({ ...form, institution_id: event.target.value })}>
          {institutions.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <label className="font-semibold" htmlFor="bname">Name</label>
        <input id="bname" className="field" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
        <label className="font-semibold" htmlFor="bcode">Code</label>
        <input id="bcode" className="field" value={form.code} onChange={(event) => setForm({ ...form, code: event.target.value })} />
        <label className="font-semibold" htmlFor="bsum">Summary</label>
        <textarea id="bsum" className="field min-h-24 py-3" value={form.summary} onChange={(event) => setForm({ ...form, summary: event.target.value })} />
        <button className="btn btn-primary" type="submit">Save building</button>
      </form>
    </div>
  );
}
