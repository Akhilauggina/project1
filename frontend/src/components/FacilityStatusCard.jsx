import StatusBadge from "./StatusBadge";
import { formatWhen, humanize } from "../utils";

export default function FacilityStatusCard({ facility, action }) {
  return (
    <article className="card p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-semibold capitalize text-teal-ink">{humanize(facility.kind)}</p>
          <h3 className="font-display text-2xl text-navy">{facility.name}</h3>
        </div>
        <StatusBadge status={facility.operational_status || facility.status} />
      </div>
      <p className="mt-3">Verified status: <StatusBadge status={facility.verification_status} /></p>
      {facility.status_note && <p className="mt-2">{facility.status_note}</p>}
      {facility.pending_reports > 0 && <p className="mt-2 font-semibold">{facility.pending_reports} report{facility.pending_reports === 1 ? "" : "s"} waiting for verification.</p>}
      {facility.status_updated_at && <p className="mt-2 text-slate-600">Updated {formatWhen(facility.status_updated_at)}</p>}
      {action && <div className="mt-4">{action}</div>}
    </article>
  );
}
