import { useEffect, useState } from "react";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";

export default function ServicesAdmin() {
  useTitle("Services");
  const toast = useToast();
  const [institutions, setInstitutions] = useState([]);
  const [institutionId, setInstitutionId] = useState("");
  const [services, setServices] = useState(null);
  const [locations, setLocations] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/institutions").then((rows) => {
      setInstitutions(rows);
      if (rows[0]) setInstitutionId(String(rows[0].id));
    }).catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!institutionId) return;
    api(`/api/services?institution_id=${institutionId}`).then(setServices).catch((err) => setError(err.message));
    api(`/api/institutions/${institutionId}`).then(async (detail) => {
      const maps = await Promise.all((detail.buildings || []).map((building) => api(`/api/buildings/${building.id}/map`)));
      setLocations(maps.flatMap((item) => item.locations.map((loc) => ({ ...loc, building_id: item.building.id }))));
    }).catch((err) => setError(err.message));
  }, [institutionId]);

  const create = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    const buildingId = locations.find((loc) => loc.id === Number(data.get("location_id")))?.building_id || locations[0]?.building_id;
    try {
      const created = await api("/api/admin/services", {
        method: "POST",
        body: {
          institution_id: Number(institutionId),
          building_id: buildingId,
          name: data.get("name"),
          summary: data.get("summary"),
          instructions: data.get("instructions"),
          documents: String(data.get("documents") || "").split(",").map((item) => item.trim()).filter(Boolean),
        },
      });
      if (data.get("location_id")) {
        await api(`/api/admin/services/${created.id}/steps`, { method: "POST", body: { location_id: Number(data.get("location_id")), title: data.get("step_title") || data.get("name"), instruction: data.get("instructions") || "Follow this service step.", include_when: "always" } });
      }
      toast.push("Service saved.");
      event.target.reset();
      setServices(await api(`/api/services?institution_id=${institutionId}`));
    } catch (err) {
      setError(err.message);
    }
  };

  const reorder = async (service, direction, index) => {
    const ids = service.steps.map((step) => step.id);
    const swap = index + direction;
    if (swap < 0 || swap >= ids.length) return;
    [ids[index], ids[swap]] = [ids[swap], ids[index]];
    try {
      await api(`/api/admin/services/${service.id}/steps/reorder`, { method: "POST", body: { step_ids: ids } });
      setServices(await api(`/api/services?institution_id=${institutionId}`));
    } catch (err) {
      setError(err.message);
    }
  };

  const addStep = async (service, event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      await api(`/api/admin/services/${service.id}/steps`, { method: "POST", body: { location_id: Number(data.get("location_id")), title: data.get("title"), instruction: data.get("instruction"), include_when: data.get("include_when") } });
      event.target.reset();
      setServices(await api(`/api/services?institution_id=${institutionId}`));
    } catch (err) {
      setError(err.message);
    }
  };

  if (!services && !error) return <LoadingSkeleton />;
  return (
    <div className="space-y-5">
      <PageHeader title="Services" lede="Order the steps a person actually completes. Reordering is saved to the database." />
      {error && <p role="alert" className="rounded-2xl bg-rose-50 p-3 text-rose-900">{error}</p>}
      <label className="font-semibold" htmlFor="institution">Institution</label>
      <select id="institution" className="field max-w-xl" value={institutionId} onChange={(event) => setInstitutionId(event.target.value)}>
        {institutions.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
      </select>
      <div className="space-y-4">
        {services?.map((service) => (
          <article key={service.id} className="card p-5">
            <h2 className="font-display text-3xl text-navy">{service.name}</h2>
            <p className="mt-2">{service.summary}</p>
            <ol className="mt-4 space-y-2">
              {service.steps.map((step, index) => (
                <li key={step.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-paper p-3">
                  <span>{index + 1}. {step.title} · {step.location_name}</span>
                  <span className="flex gap-2">
                    <button className="btn btn-ghost" onClick={() => reorder(service, -1, index)} aria-label={`Move ${step.title} up`}>Up</button>
                    <button className="btn btn-ghost" onClick={() => reorder(service, 1, index)} aria-label={`Move ${step.title} down`}>Down</button>
                  </span>
                </li>
              ))}
            </ol>
            <form className="mt-4 grid gap-2 md:grid-cols-2" onSubmit={(event) => addStep(service, event)}>
              <input name="title" className="field" placeholder="Step title" aria-label="Step title" required />
              <select name="location_id" className="field" aria-label="Step location" required>
                {locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}
              </select>
              <input name="instruction" className="field md:col-span-2" placeholder="Instruction" aria-label="Instruction" required />
              <select name="include_when" className="field" aria-label="When to include this step">
                <option value="always">Always</option>
                <option value="accessible_waiting">When accessible waiting is preferred</option>
                <option value="staff_assistance">When staff assistance is requested</option>
              </select>
              <button className="btn btn-primary" type="submit">Add step</button>
            </form>
          </article>
        ))}
      </div>
      <form className="card grid gap-3 p-5" onSubmit={create}>
        <h2 className="font-display text-2xl text-navy">Add a service</h2>
        <input name="name" className="field" placeholder="Service name" aria-label="Service name" required />
        <textarea name="summary" className="field min-h-20 py-3" placeholder="Summary" aria-label="Summary" required />
        <textarea name="instructions" className="field min-h-20 py-3" placeholder="Instructions" aria-label="Instructions" />
        <input name="documents" className="field" placeholder="Documents, separated by commas" aria-label="Documents" />
        <select name="location_id" className="field" aria-label="First step location">
          <option value="">No first step yet</option>
          {locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}
        </select>
        <input name="step_title" className="field" placeholder="First step title" aria-label="First step title" />
        <button className="btn btn-primary" type="submit">Create service</button>
      </form>
    </div>
  );
}
