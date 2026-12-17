import { useEffect, useState } from "react";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";

export default function LocationsAdmin() {
  useTitle("Locations");
  const toast = useToast();
  const [institutions, setInstitutions] = useState([]);
  const [buildings, setBuildings] = useState([]);
  const [buildingId, setBuildingId] = useState("");
  const [map, setMap] = useState(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/institutions").then(async (rows) => {
      setInstitutions(rows);
      if (rows[0]) {
        const detail = await api(`/api/institutions/${rows[0].id}`);
        setBuildings(detail.buildings);
        setBuildingId(String(detail.buildings[0]?.id || ""));
      }
    }).catch((err) => setError(err.message));
  }, []);
  useEffect(() => {
    if (!buildingId) return;
    api(`/api/buildings/${buildingId}/map`).then(setMap).catch((err) => setError(err.message));
  }, [buildingId]);

  const chooseInstitution = async (id) => {
    const detail = await api(`/api/institutions/${id}`);
    setBuildings(detail.buildings);
    setBuildingId(String(detail.buildings[0]?.id || ""));
  };

  const addFeature = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      await api("/api/admin/features", { method: "POST", body: { location_id: Number(data.get("location_id")), name: data.get("name"), description: data.get("description"), status: data.get("status"), verification_status: data.get("verification_status") } });
      toast.push("Feature saved.");
      event.target.reset();
      setMap(await api(`/api/buildings/${buildingId}/map`));
    } catch (err) {
      setError(err.message);
    }
  };

  if (!map && !error) return <LoadingSkeleton />;
  const locations = (map?.locations || []).filter((loc) => loc.name.toLowerCase().includes(query.toLowerCase()) || loc.kind.includes(query.toLowerCase()));
  return (
    <div className="space-y-5">
      <PageHeader title="Locations and features" lede="Search the locations in a building. Features keep their own status and are not assumed accessible." />
      {error && <p role="alert" className="text-rose-800">{error}</p>}
      <div className="grid gap-3 md:grid-cols-3">
        <select className="field" aria-label="Institution" onChange={(event) => chooseInstitution(event.target.value)}>
          {institutions.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <select className="field" aria-label="Building" value={buildingId} onChange={(event) => setBuildingId(event.target.value)}>
          {buildings.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <input className="field" aria-label="Search locations" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search locations" />
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        {locations.map((loc) => (
          <article key={loc.id} className="card p-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-semibold">{loc.name}</h2>
              <StatusBadge status={loc.operational_status} />
            </div>
            <p className="capitalize">{loc.kind} · {loc.code}</p>
            <StatusBadge status={loc.verification_status} />
          </article>
        ))}
      </div>
      <form className="card grid gap-3 p-5 md:grid-cols-2" onSubmit={addFeature}>
        <h2 className="font-display text-2xl text-navy md:col-span-2">Add an accessibility feature</h2>
        <select name="location_id" className="field" aria-label="Location" required>
          {map?.locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}
        </select>
        <input name="name" className="field" placeholder="Feature name" aria-label="Feature name" required />
        <textarea name="description" className="field min-h-20 py-3 md:col-span-2" placeholder="Description" aria-label="Description" />
        <select name="status" className="field" aria-label="Status" defaultValue="unknown">
          {["unknown", "available", "temporarily_unavailable", "restricted", "under_maintenance"].map((status) => <option key={status}>{status}</option>)}
        </select>
        <select name="verification_status" className="field" aria-label="Verification" defaultValue="unverified">
          <option value="unverified">unverified</option>
          <option value="verified">verified</option>
        </select>
        <button className="btn btn-primary" type="submit">Save feature</button>
      </form>
      <section>
        <h2 className="mb-3 font-display text-2xl text-navy">Recorded features</h2>
        <div className="space-y-2">
          {map?.features.map((feature) => (
            <p key={feature.id} className="card p-4">{feature.name} · {map.locations.find((loc) => loc.id === feature.location_id)?.name} · {feature.status} · {feature.verification_status}</p>
          ))}
        </div>
      </section>
    </div>
  );
}
