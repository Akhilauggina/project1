import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import BuildingMap from "../../components/BuildingMap";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";

const KINDS = ["entrance", "corridor", "counter", "elevator", "stairs", "ramp", "waiting", "toilet", "department", "landmark"];

export default function BuildingEditor() {
  const { id } = useParams();
  const toast = useToast();
  const [map, setMap] = useState(null);
  const [tab, setTab] = useState("map");
  const [selected, setSelected] = useState(null);
  const [connectFrom, setConnectFrom] = useState(null);
  const [error, setError] = useState("");
  useTitle(map?.building.name || "Building editor");

  const load = () => api(`/api/buildings/${id}/map`).then((data) => {
    setMap(data);
    setSelected((current) => data.locations.find((loc) => loc.id === current?.id) || null);
  }).catch((err) => setError(err.message));
  useEffect(() => { load(); }, [id]);

  const select = (location) => {
    if (connectFrom && connectFrom.id !== location.id) {
      setSelected({ connect: true, source: connectFrom, destination: location });
      setConnectFrom(null);
      return;
    }
    setSelected(location);
  };

  const saveLocation = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      await api(`/api/admin/locations/${selected.id}`, {
        method: "PATCH",
        body: {
          name: data.get("name"),
          short_name: data.get("short_name"),
          kind: data.get("kind"),
          x: Number(data.get("x")),
          y: Number(data.get("y")),
          description: data.get("description"),
          operational_status: data.get("operational_status"),
          verification_status: data.get("verification_status"),
          floor_id: Number(data.get("floor_id")),
        },
      });
      toast.push("Location saved.");
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const nudge = async (dx, dy) => {
    await api(`/api/admin/locations/${selected.id}`, { method: "PATCH", body: { x: selected.x + dx, y: selected.y + dy } });
    load();
  };

  const addLocation = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      await api("/api/admin/locations", {
        method: "POST",
        body: {
          building_id: Number(id),
          floor_id: Number(data.get("floor_id")),
          code: data.get("code"),
          name: data.get("name"),
          short_name: data.get("short_name"),
          kind: data.get("kind"),
          x: Number(data.get("x") || 120),
          y: Number(data.get("y") || 120),
          description: data.get("description") || "",
          operational_status: "unknown",
          verification_status: "unverified",
        },
      });
      event.target.reset();
      toast.push("Location added. Status starts as unknown until you verify it.");
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const addFloor = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      await api("/api/admin/floors", { method: "POST", body: { building_id: Number(id), name: data.get("name"), level: Number(data.get("level")) } });
      event.target.reset();
      toast.push("Floor added.");
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const addConnection = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    const stairs = data.get("has_stairs") === "on";
    try {
      await api("/api/admin/connections", {
        method: "POST",
        body: {
          building_id: Number(id),
          source_location_id: selected.source.id,
          destination_location_id: selected.destination.id,
          distance_m: Number(data.get("distance_m")),
          has_stairs: stairs,
          step_free: stairs ? false : data.get("step_free") === "on",
          has_ramp: data.get("has_ramp") === "on",
          elevator_dependent: data.get("elevator_dependent") === "on",
          depends_on_location_id: data.get("depends_on_location_id") ? Number(data.get("depends_on_location_id")) : null,
          surface_condition: data.get("surface_condition"),
          status: data.get("status"),
          verification_status: data.get("verification_status"),
          notes: data.get("notes") || "",
        },
      });
      setSelected(null);
      toast.push("Connection saved in both directions.");
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const updateConnection = async (conn, verification) => {
    try {
      await api(`/api/admin/connections/${conn.id}`, {
        method: "PATCH",
        body: {
          building_id: Number(id),
          source_location_id: conn.source_location_id,
          destination_location_id: conn.destination_location_id,
          distance_m: conn.distance_m,
          has_stairs: conn.has_stairs,
          step_free: conn.step_free,
          has_ramp: conn.has_ramp,
          elevator_dependent: conn.elevator_dependent,
          depends_on_location_id: conn.depends_on_location_id,
          surface_condition: conn.surface_condition,
          status: conn.status,
          verification_status: verification,
          notes: conn.notes || "",
        },
      });
      toast.push("Connection verification updated.");
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (error && !map) return <p role="alert">{error}</p>;
  if (!map) return <LoadingSkeleton />;
  const uniqueLinks = [];
  const seen = new Set();
  for (const conn of map.connections) {
    const key = [conn.source_location_id, conn.destination_location_id].sort((a, b) => a - b).join(":");
    if (seen.has(key)) continue;
    seen.add(key);
    uniqueLinks.push(conn);
  }

  return (
    <div className="space-y-5">
      <PageHeader eyebrow={map.building.institution_name} title={map.building.name} lede="Move locations, connect them, and mark which links are verified. Unknown stays unknown until you change it." />
      {error && <p role="alert" className="rounded-2xl bg-rose-50 p-3 text-rose-900">{error}</p>}
      <div className="flex flex-wrap gap-2">
        {["map", "connections", "add"].map((value) => (
          <button key={value} className={`min-h-11 rounded-full px-4 font-semibold capitalize ${tab === value ? "bg-navy text-white" : "bg-white"}`} onClick={() => setTab(value)}>{value}</button>
        ))}
        <button className={`min-h-11 rounded-full px-4 font-semibold ${connectFrom ? "bg-teal-deep text-white" : "bg-white"}`} onClick={() => {
          if (connectFrom) { setConnectFrom(null); return; }
          if (!selected?.id) { setError("Select a location on the map, then connect it to another."); return; }
          setError("");
          setConnectFrom(selected);
        }}>
          {connectFrom ? `Connecting from ${connectFrom.short_name}. Choose a destination.` : "Connect two locations"}
        </button>
      </div>
      {tab === "map" && (
        <div className="grid gap-5 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <BuildingMap map={map} activeLocationId={selected?.id} onSelect={select} />
          </div>
          <div className="lg:col-span-5">
            {selected?.connect ? (
              <form key={`${selected.source.id}-${selected.destination.id}`} className="card space-y-3 p-5" onSubmit={addConnection}>
                <h2 className="font-display text-2xl text-navy">{selected.source.short_name} to {selected.destination.short_name}</h2>
                <label className="font-semibold" htmlFor="distance">Distance in metres</label>
                <input id="distance" name="distance_m" type="number" min="1" className="field" required defaultValue={10} />
                <label className="flex min-h-11 items-center gap-2"><input name="has_stairs" type="checkbox" /> Has stairs</label>
                <label className="flex min-h-11 items-center gap-2"><input name="step_free" type="checkbox" defaultChecked /> Step-free</label>
                <label className="flex min-h-11 items-center gap-2"><input name="has_ramp" type="checkbox" /> Ramp</label>
                <label className="flex min-h-11 items-center gap-2"><input name="elevator_dependent" type="checkbox" /> Depends on an elevator</label>
                <label className="font-semibold" htmlFor="depends">Elevator or facility it depends on</label>
                <select id="depends" name="depends_on_location_id" className="field">
                  <option value="">None</option>
                  {map.locations.map((loc) => <option key={loc.id} value={loc.id}>{loc.name}</option>)}
                </select>
                <label className="font-semibold" htmlFor="surface">Surface</label>
                <select id="surface" name="surface_condition" className="field"><option value="smooth">Smooth</option><option value="uneven">Uneven</option><option value="unknown">Unknown</option></select>
                <label className="font-semibold" htmlFor="cstatus">Status</label>
                <select id="cstatus" name="status" className="field"><option value="available">Available</option><option value="unknown">Unknown</option><option value="restricted">Restricted</option><option value="temporarily_unavailable">Temporarily unavailable</option><option value="under_maintenance">Under maintenance</option></select>
                <label className="font-semibold" htmlFor="cver">Verification</label>
                <select id="cver" name="verification_status" className="field" defaultValue="unverified"><option value="unverified">Unverified</option><option value="verified">Verified</option></select>
                <input name="notes" className="field" placeholder="Notes" />
                <button className="btn btn-primary" type="submit">Save connection</button>
              </form>
            ) : selected?.id ? (
              <form key={selected.id} className="card space-y-3 p-5" onSubmit={saveLocation}>
                <h2 className="font-display text-2xl text-navy">Edit {selected.short_name}</h2>
                <label className="font-semibold" htmlFor="lname">Name</label>
                <input id="lname" name="name" className="field" defaultValue={selected.name} />
                <label className="font-semibold" htmlFor="lshort">Short name</label>
                <input id="lshort" name="short_name" className="field" defaultValue={selected.short_name} />
                <label className="font-semibold" htmlFor="lkind">Kind</label>
                <select id="lkind" name="kind" className="field" defaultValue={selected.kind}>{KINDS.map((kind) => <option key={kind}>{kind}</option>)}</select>
                <label className="font-semibold" htmlFor="lfloor">Floor</label>
                <select id="lfloor" name="floor_id" className="field" defaultValue={selected.floor_id}>{map.floors.map((floor) => <option key={floor.id} value={floor.id}>{floor.name}</option>)}</select>
                <div className="grid grid-cols-2 gap-2">
                  <input name="x" type="number" className="field" defaultValue={selected.x} aria-label="X position" />
                  <input name="y" type="number" className="field" defaultValue={selected.y} aria-label="Y position" />
                </div>
                <div className="flex flex-wrap gap-2">
                  <button type="button" className="btn btn-ghost" onClick={() => nudge(-20, 0)}>Left</button>
                  <button type="button" className="btn btn-ghost" onClick={() => nudge(20, 0)}>Right</button>
                  <button type="button" className="btn btn-ghost" onClick={() => nudge(0, -20)}>Up</button>
                  <button type="button" className="btn btn-ghost" onClick={() => nudge(0, 20)}>Down</button>
                </div>
                <textarea name="description" className="field min-h-20 py-3" defaultValue={selected.description} aria-label="Description" />
                <select name="operational_status" className="field" defaultValue={selected.operational_status} aria-label="Operational status">
                  {["available", "temporarily_unavailable", "restricted", "under_maintenance", "unknown"].map((status) => <option key={status}>{status}</option>)}
                </select>
                <select name="verification_status" className="field" defaultValue={selected.verification_status} aria-label="Verification">
                  <option value="unverified">unverified</option>
                  <option value="verified">verified</option>
                </select>
                <button className="btn btn-primary" type="submit">Save location</button>
              </form>
            ) : <p className="card p-5">Select a location on the map. Use Connect two locations to add a link.</p>}
          </div>
        </div>
      )}
      {tab === "connections" && (
        <div className="space-y-3">
          {uniqueLinks.map((conn) => {
            const src = map.locations.find((loc) => loc.id === conn.source_location_id);
            const dst = map.locations.find((loc) => loc.id === conn.destination_location_id);
            return (
              <article key={conn.id} className="card flex flex-wrap items-center justify-between gap-3 p-4">
                <div>
                  <h2 className="font-semibold">{src?.name} to {dst?.name}</h2>
                  <p>{conn.distance_m} m · {conn.has_stairs ? "stairs" : conn.has_ramp ? "ramp" : conn.elevator_dependent ? "elevator" : "walk"} · {conn.verification_status}</p>
                </div>
                <select className="field max-w-48" aria-label={`Verification for ${src?.name} to ${dst?.name}`} value={conn.verification_status} onChange={(event) => updateConnection(conn, event.target.value)}>
                  <option value="unverified">Unverified</option>
                  <option value="verified">Verified</option>
                </select>
              </article>
            );
          })}
        </div>
      )}
      {tab === "add" && (
        <div className="grid gap-5 lg:grid-cols-2">
          <form className="card space-y-3 p-5" onSubmit={addFloor}>
            <h2 className="font-display text-2xl text-navy">Add a floor</h2>
            <input name="name" className="field" placeholder="Floor name" aria-label="Floor name" required />
            <input name="level" type="number" min="0" className="field" placeholder="Level number" aria-label="Level number" required />
            <button className="btn btn-primary" type="submit">Add floor</button>
          </form>
          <form className="card space-y-3 p-5" onSubmit={addLocation}>
            <h2 className="font-display text-2xl text-navy">Add a location</h2>
            <select name="floor_id" className="field" aria-label="Floor" required>{map.floors.map((floor) => <option key={floor.id} value={floor.id}>{floor.name}</option>)}</select>
            <input name="name" className="field" placeholder="Name" aria-label="Location name" required />
            <input name="short_name" className="field" placeholder="Short name" aria-label="Short name" required />
            <input name="code" className="field" placeholder="Code" aria-label="Code" required />
            <select name="kind" className="field" aria-label="Kind">{KINDS.map((kind) => <option key={kind}>{kind}</option>)}</select>
            <div className="grid grid-cols-2 gap-2">
              <input name="x" type="number" className="field" placeholder="X" aria-label="X" defaultValue={140} />
              <input name="y" type="number" className="field" placeholder="Y" aria-label="Y" defaultValue={140} />
            </div>
            <textarea name="description" className="field min-h-20 py-3" placeholder="Description" aria-label="Description" />
            <button className="btn btn-primary" type="submit">Add location</button>
          </form>
        </div>
      )}
    </div>
  );
}
