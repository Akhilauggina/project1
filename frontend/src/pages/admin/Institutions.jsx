import { useEffect, useState } from "react";
import ConfirmationDialog from "../../components/ConfirmationDialog";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import Modal from "../../components/Modal";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";

const BLANK = { name: "", kind: "hospital", summary: "", address: "", city: "AccessFlow City", phone: "", hours: "", data_origin: "sample" };

export default function InstitutionsAdmin() {
  useTitle("Institutions");
  const toast = useToast();
  const [rows, setRows] = useState(null);
  const [form, setForm] = useState(null);
  const [editing, setEditing] = useState(null);
  const [remove, setRemove] = useState(null);
  const [error, setError] = useState("");
  const load = () => api("/api/institutions").then(setRows).catch((err) => setError(err.message));
  useEffect(() => { load(); }, []);

  const save = async (event) => {
    event.preventDefault();
    const payload = { ...form, summary: form.summary, name: form.name };
    if (payload.name.trim().length < 2 || payload.summary.trim().length < 8) {
      setError("Name and a summary of at least 8 characters are required.");
      return;
    }
    try {
      if (editing) await api(`/api/admin/institutions/${editing}`, { method: "PATCH", body: payload });
      else await api("/api/admin/institutions", { method: "POST", body: payload });
      setForm(null);
      setEditing(null);
      toast.push("Institution saved. New records stay marked as sample data.");
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const destroy = async () => {
    try {
      await api(`/api/admin/institutions/${remove.id}`, { method: "DELETE" });
      setRemove(null);
      load();
    } catch (err) {
      setRemove(null);
      setError(err.message);
    }
  };

  if (!rows && !error) return <LoadingSkeleton />;
  return (
    <div>
      <PageHeader title="Institutions" lede="Created records are sample or unverified entries. This app does not certify a real building." actions={<button className="btn btn-primary" onClick={() => { setEditing(null); setForm(BLANK); }}>Add institution</button>} />
      {error && <p role="alert" className="mb-4 rounded-2xl bg-rose-50 p-3 text-rose-900">{error}</p>}
      <div className="space-y-3">
        {rows?.map((row) => (
          <article key={row.id} className="card flex flex-wrap items-center justify-between gap-3 p-5">
            <div>
              <h2 className="font-display text-2xl text-navy">{row.name}</h2>
              <p className="capitalize">{row.kind} · {row.city}</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge status={row.data_origin} />
              <button className="btn btn-ghost" onClick={() => { setEditing(row.id); setForm({ name: row.name, kind: row.kind, summary: row.summary, address: row.address, city: row.city, phone: row.phone, hours: row.hours, data_origin: row.data_origin }); }}>Edit</button>
              <button className="btn btn-danger" onClick={() => setRemove(row)}>Delete</button>
            </div>
          </article>
        ))}
      </div>
      <Modal open={Boolean(form)} title={editing ? "Edit institution" : "Add institution"} onClose={() => setForm(null)}>
        {form && (
          <form className="grid gap-3" onSubmit={save}>
            {["name", "summary", "address", "city", "phone", "hours"].map((key) => (
              <div key={key}>
                <label className="mb-1 block font-semibold capitalize" htmlFor={key}>{key}</label>
                {key === "summary" ? <textarea id={key} className="field min-h-24 py-3" value={form[key]} onChange={(event) => setForm({ ...form, [key]: event.target.value })} /> : <input id={key} className="field" value={form[key]} onChange={(event) => setForm({ ...form, [key]: event.target.value })} />}
              </div>
            ))}
            <label className="font-semibold" htmlFor="kind">Kind</label>
            <select id="kind" className="field" value={form.kind} onChange={(event) => setForm({ ...form, kind: event.target.value })}>
              <option value="hospital">Hospital</option>
              <option value="bank">Bank</option>
              <option value="government">Government</option>
            </select>
            <label className="font-semibold" htmlFor="origin">Data origin</label>
            <select id="origin" className="field" value={form.data_origin} onChange={(event) => setForm({ ...form, data_origin: event.target.value })}>
              <option value="sample">Sample</option>
              <option value="unverified_entry">Unverified entry</option>
            </select>
            <button className="btn btn-primary" type="submit">Save</button>
          </form>
        )}
      </Modal>
      <ConfirmationDialog open={Boolean(remove)} title="Delete institution?" message="This fails if journeys or other records still use it." confirmLabel="Delete" tone="danger" onClose={() => setRemove(null)} onConfirm={destroy} />
    </div>
  );
}
