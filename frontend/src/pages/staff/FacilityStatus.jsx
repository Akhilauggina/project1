import { useEffect, useState } from "react";
import FacilityStatusCard from "../../components/FacilityStatusCard";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";

export default function FacilityStatus() {
  useTitle("Facility status");
  const toast = useToast();
  const { user } = useAuth();
  const [institutions, setInstitutions] = useState([]);
  const [buildingId, setBuildingId] = useState("");
  const [buildings, setBuildings] = useState([]);
  const [facilities, setFacilities] = useState(null);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/institutions").then(async (rows) => {
      const visible = user?.institution_id ? rows.filter((item) => item.id === user.institution_id) : rows;
      setInstitutions(visible);
      if (visible[0]) {
        const detail = await api(`/api/institutions/${visible[0].id}`);
        setBuildings(detail.buildings || []);
        setBuildingId(String(detail.buildings?.[0]?.id || ""));
      }
    }).catch((err) => setError(err.message));
  }, [user]);

  useEffect(() => {
    if (!buildingId) return;
    api(`/api/facilities?building_id=${buildingId}`).then(setFacilities).catch((err) => setError(err.message));
  }, [buildingId]);

  const chooseInstitution = async (id) => {
    const detail = institutions.find((item) => String(item.id) === id) || await api(`/api/institutions/${id}`);
    const full = detail.buildings ? detail : await api(`/api/institutions/${id}`);
    setBuildings(full.buildings || []);
    setBuildingId(String(full.buildings?.[0]?.id || ""));
  };

  const submit = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    if (String(data.get("description")).trim().length < 8) {
      toast.push("Describe the condition in at least 8 characters.", "error");
      return;
    }
    try {
      const result = await api("/api/facility-reports", { method: "POST", body: { location_id: selected.id, status: data.get("status"), description: data.get("description") } });
      toast.push(result.notice);
      setSelected(null);
      setFacilities(await api(`/api/facilities?building_id=${buildingId}`));
    } catch (err) {
      toast.push(err.message, "error");
    }
  };

  if (error) return <p role="alert">{error}</p>;
  if (!facilities) return <LoadingSkeleton />;
  return (
    <div className="space-y-5">
      <PageHeader title="Facility status" lede="A staff report stays pending until an administrator verifies it. Routes do not change before that." />
      <div className="grid gap-4 md:grid-cols-2">
        <div>
          <label className="mb-1 block font-semibold" htmlFor="institution">Institution</label>
          <select id="institution" className="field" onChange={(event) => chooseInstitution(event.target.value)}>
            {institutions.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </div>
        <div>
          <label className="mb-1 block font-semibold" htmlFor="building">Building</label>
          <select id="building" className="field" value={buildingId} onChange={(event) => setBuildingId(event.target.value)}>
            {buildings.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </div>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        {facilities.map((facility) => (
          <FacilityStatusCard key={facility.id} facility={facility} action={<button className="btn btn-primary" onClick={() => setSelected(facility)} aria-label={`Report condition for ${facility.name}`}>Report condition</button>} />
        ))}
      </div>
      {selected && (
        <form className="card space-y-3 p-5" onSubmit={submit}>
          <h2 className="font-display text-3xl text-navy">Report {selected.name}</h2>
          <label className="block font-semibold" htmlFor="status">Status you observed</label>
          <select id="status" name="status" className="field" defaultValue="temporarily_unavailable">
            <option value="available">Available</option>
            <option value="temporarily_unavailable">Temporarily unavailable</option>
            <option value="restricted">Restricted</option>
            <option value="under_maintenance">Under maintenance</option>
            <option value="unknown">Unknown</option>
          </select>
          <label className="block font-semibold" htmlFor="description">Reason</label>
          <textarea id="description" name="description" className="field min-h-28 py-3" required minLength={8} />
          <div className="flex gap-3">
            <button className="btn btn-primary" type="submit">Submit report</button>
            <button className="btn btn-ghost" type="button" onClick={() => setSelected(null)}>Cancel</button>
          </div>
        </form>
      )}
    </div>
  );
}
