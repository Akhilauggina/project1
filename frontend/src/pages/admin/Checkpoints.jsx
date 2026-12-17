import { useEffect, useState } from "react";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api, apiBlob } from "../../services/api";
import { useToast } from "../../context/ToastContext";

export default function CheckpointsAdmin() {
  useTitle("QR checkpoints");
  const toast = useToast();
  const [rows, setRows] = useState(null);
  const [locations, setLocations] = useState([]);
  const [error, setError] = useState("");
  const load = async () => {
    const checkpoints = await api("/api/admin/checkpoints");
    setRows(checkpoints);
    const institutions = await api("/api/institutions");
    const details = await Promise.all(institutions.map((item) => api(`/api/institutions/${item.id}`)));
    const maps = await Promise.all(details.flatMap((detail) => detail.buildings.map((building) => api(`/api/buildings/${building.id}/map`))));
    setLocations(maps.flatMap((item) => item.locations));
  };
  useEffect(() => { load().catch((err) => setError(err.message)); }, []);

  const create = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      const created = await api("/api/admin/checkpoints", { method: "POST", body: { location_id: Number(data.get("location_id")), label: data.get("label"), active: true, verification_status: "verified" } });
      toast.push(`Checkpoint ${created.code} created. The QR contains only this code.`);
      event.target.reset();
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const toggle = async (row) => {
    await api(`/api/admin/checkpoints/${row.id}`, { method: "PATCH", body: { active: !row.active } });
    load();
  };

  const download = async (row) => {
    const blob = await apiBlob(`/api/admin/checkpoints/${row.id}/qr`);
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${row.code}.png`;
    link.click();
    URL.revokeObjectURL(url);
  };

  if (!rows && !error) return <LoadingSkeleton />;
  return (
    <div className="space-y-5">
      <PageHeader title="QR checkpoints" lede="Codes identify a place. They do not contain a person's name, profile, or journey." />
      {error && <p role="alert" className="text-rose-800">{error}</p>}
      <form className="card grid gap-3 p-5 md:grid-cols-[1fr_1fr_auto]" onSubmit={create}>
        <select name="location_id" className="field" aria-label="Location" required>
          {locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}
        </select>
        <input name="label" className="field" placeholder="Label" aria-label="Label" required />
        <button className="btn btn-primary" type="submit">Add checkpoint</button>
      </form>
      <div className="space-y-3">
        {rows?.map((row) => (
          <article key={row.id} className="card flex flex-wrap items-center justify-between gap-3 p-4">
            <div>
              <h2 className="font-semibold">{row.label}</h2>
              <p>{row.location_name} · {row.code}</p>
              <p className="text-slate-600">Payload {row.payload}</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge status={row.active ? "available" : "temporarily_unavailable"} label={row.active ? "Active" : "Inactive"} />
              <button className="btn btn-ghost" onClick={() => download(row)}>Download QR</button>
              <button className="btn btn-ghost" onClick={() => toggle(row)}>{row.active ? "Deactivate" : "Activate"}</button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
