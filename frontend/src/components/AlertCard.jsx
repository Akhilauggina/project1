import { Link } from "react-router-dom";
import { formatWhen } from "../utils";

export default function AlertCard({ alert }) {
  const data = alert.data || {};
  return (
    <article className={`rounded-3xl border-l-8 bg-white p-5 shadow-card ${alert.kind === "disruption" ? "border-amber-600" : "border-teal-ink"}`}>
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-display text-2xl text-navy">{alert.title}</h3>
        {!alert.read && <span className="rounded-full bg-lavender px-3 py-1 font-semibold text-lavender-ink">Unread</span>}
      </div>
      <p className="mt-2 text-lg">{alert.body}</p>
      <dl className="mt-3 grid gap-1 text-slate-700 sm:grid-cols-2">
        {data.facility && <div><dt className="font-semibold">Facility</dt><dd>{data.facility}</dd></div>}
        {data.status && <div><dt className="font-semibold">Status</dt><dd className="capitalize">{String(data.status).replaceAll("_", " ")}</dd></div>}
        <div><dt className="font-semibold">When</dt><dd>{formatWhen(alert.created_at)}</dd></div>
      </dl>
      {alert.journey_id && <Link className="btn btn-primary mt-4" to={`/app/journey/${alert.journey_id}`}>Open journey</Link>}
    </article>
  );
}
