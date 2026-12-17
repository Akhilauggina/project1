import { useMemo, useState } from "react";
import { humanize } from "../utils";

function lineStyle(conn, onRoute, proposed, invalid) {
  if (onRoute && invalid) return { stroke: "#9f1239", width: 7, dash: "7 6" };
  if (onRoute) return { stroke: "#111827", width: 7, dash: undefined };
  if (proposed) return { stroke: "#0F766E", width: 6, dash: "10 6" };
  if (conn.has_stairs || !conn.step_free) return { stroke: "#374151", width: 3, dash: "7 6" };
  if (conn.elevator_dependent) return { stroke: "#5B4DC7", width: 3, dash: "2 7" };
  if (conn.has_ramp) return { stroke: "#0F766E", width: 4, dash: undefined };
  if (conn.verification_status !== "verified" || conn.status === "unknown") return { stroke: "#6b7280", width: 3, dash: "2 5" };
  if (conn.status === "temporarily_unavailable" || conn.status === "under_maintenance") return { stroke: "#9f1239", width: 3, dash: "6 4" };
  return { stroke: "#13B8A6", width: 3, dash: undefined };
}

export default function BuildingMap({ map, routeConnectionIds = [], proposedConnectionIds = [], activeLocationId, invalid = false, onSelect }) {
  const floors = map?.floors || [];
  const [floorId, setFloorId] = useState(floors[0]?.id);
  const [scale, setScale] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [drag, setDrag] = useState(null);
  const locations = map?.locations || [];
  const byId = useMemo(() => Object.fromEntries(locations.map((loc) => [loc.id, loc])), [locations]);
  const visibleLocations = locations.filter((loc) => loc.floor_id === floorId);
  const links = useMemo(() => {
    const seen = new Set();
    const rows = [];
    for (const conn of map?.connections || []) {
      const key = [conn.source_location_id, conn.destination_location_id].sort((a, b) => a - b).join(":");
      if (seen.has(key)) continue;
      seen.add(key);
      const src = byId[conn.source_location_id];
      const dst = byId[conn.destination_location_id];
      if (!src || !dst) continue;
      if (src.floor_id !== floorId || dst.floor_id !== floorId) continue;
      const onRoute = routeConnectionIds.includes(conn.id) || routeConnectionIds.includes(conn.reverse_id);
      const proposed = proposedConnectionIds.includes(conn.id) || proposedConnectionIds.includes(conn.reverse_id);
      rows.push({ conn, src, dst, onRoute, proposed });
    }
    return rows;
  }, [map, byId, floorId, routeConnectionIds, proposedConnectionIds]);

  const onKey = (event) => {
    if (event.key === "+" || event.key === "=") setScale((value) => Math.min(2.6, value + 0.2));
    if (event.key === "-" || event.key === "_") setScale((value) => Math.max(0.7, value - 0.2));
    if (event.key === "ArrowLeft") setPan((value) => ({ ...value, x: value.x + 24 }));
    if (event.key === "ArrowRight") setPan((value) => ({ ...value, x: value.x - 24 }));
    if (event.key === "ArrowUp") setPan((value) => ({ ...value, y: value.y + 24 }));
    if (event.key === "ArrowDown") setPan((value) => ({ ...value, y: value.y - 24 }));
  };

  return (
    <div className="card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-4">
        <div role="tablist" aria-label="Floors" className="flex flex-wrap gap-2">
          {floors.map((floor) => (
            <button key={floor.id} role="tab" aria-selected={floor.id === floorId} className={`min-h-11 rounded-full px-4 font-semibold ${floor.id === floorId ? "bg-navy text-white" : "bg-slate-100 text-navy"}`} onClick={() => setFloorId(floor.id)}>
              {floor.name}
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <button className="btn btn-ghost px-3" onClick={() => setScale((value) => Math.min(2.6, value + 0.2))} aria-label="Zoom in">+</button>
          <button className="btn btn-ghost px-3" onClick={() => setScale((value) => Math.max(0.7, value - 0.2))} aria-label="Zoom out">−</button>
          <button className="btn btn-ghost" onClick={() => { setScale(1); setPan({ x: 0, y: 0 }); }}>Reset</button>
        </div>
      </div>
      <div
        className="relative h-[28rem] overflow-hidden bg-[#f3f1ea]"
        role="application"
        tabIndex={0}
        aria-label="Building map. Use the route list for the same information. Arrow keys pan. Plus and minus zoom."
        onKeyDown={onKey}
        onPointerDown={(event) => {
          if (event.target.closest("[data-location]")) return;
          setDrag({ x: event.clientX, y: event.clientY, pan });
        }}
        onPointerMove={(event) => {
          if (!drag) return;
          setPan({ x: drag.pan.x + event.clientX - drag.x, y: drag.pan.y + event.clientY - drag.y });
        }}
        onPointerUp={() => setDrag(null)}
        onPointerLeave={() => setDrag(null)}
      >
        <svg viewBox="0 0 820 520" className="h-full w-full" style={{ transform: `translate(${pan.x}px, ${pan.y}px) scale(${scale})`, transformOrigin: "center" }}>
          <rect x="24" y="24" width="772" height="472" rx="28" fill="#fff" stroke="#E9E5FF" strokeWidth="8" />
          {links.map(({ conn, src, dst, onRoute, proposed }) => {
            const style = lineStyle(conn, onRoute, proposed, invalid);
            const label = conn.has_stairs ? "Stairs" : conn.elevator_dependent ? "Elevator" : conn.has_ramp ? "Ramp" : conn.verification_status !== "verified" ? "Unverified" : "Walk";
            return (
              <g key={conn.id}>
                {conn.has_ramp && <line x1={src.x} y1={src.y + 6} x2={dst.x} y2={dst.y + 6} stroke={style.stroke} strokeWidth="2" />}
                <line x1={src.x} y1={src.y} x2={dst.x} y2={dst.y} stroke={style.stroke} strokeWidth={style.width} strokeDasharray={style.dash} strokeLinecap="round" />
                <title>{`${src.short_name} to ${dst.short_name}. ${label}. ${humanize(conn.status)}. ${humanize(conn.verification_status)}.`}</title>
              </g>
            );
          })}
          {visibleLocations.map((loc) => {
            const active = loc.id === activeLocationId;
            const onRoute = routeConnectionIds.length === 0 || links.some((link) => (link.onRoute || link.proposed) && (link.src.id === loc.id || link.dst.id === loc.id));
            return (
              <g key={loc.id} data-location="true" transform={`translate(${loc.x} ${loc.y})`} onClick={() => onSelect?.(loc)} className={onSelect ? "cursor-pointer" : undefined}>
                <circle r={active ? 20 : 15} fill={active ? "#111827" : "#fff"} stroke={loc.operational_status === "unknown" ? "#6b7280" : onRoute ? "#0F766E" : "#111827"} strokeWidth="3" strokeDasharray={loc.operational_status === "unknown" || loc.verification_status !== "verified" ? "3 3" : undefined} />
                <text y="5" textAnchor="middle" fontSize="12" fill={active ? "#fff" : "#111827"} fontFamily="Outfit, sans-serif">{String(loc.kind || "?").slice(0, 1).toUpperCase()}</text>
                <text y="36" textAnchor="middle" fontSize="15" fontFamily="Outfit, sans-serif" fill="#111827" stroke="#fff" strokeWidth="5" paintOrder="stroke">{loc.short_name}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <ul className="flex flex-wrap gap-3 border-t border-slate-100 p-4 text-slate-800">
        <li className="font-semibold">Solid teal: step-free walk</li>
        <li className="font-semibold">Double line: ramp</li>
        <li className="font-semibold">Dashed: stairs</li>
        <li className="font-semibold">Dotted violet: elevator</li>
        <li className="font-semibold">Gray dash: unverified or unknown</li>
        <li className="font-semibold">Thick navy: planned route</li>
      </ul>
    </div>
  );
}
