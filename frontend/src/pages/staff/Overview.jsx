import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import FacilityStatusCard from "../../components/FacilityStatusCard";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { formatWhen, humanize } from "../../utils";

export default function Overview() {
  useTitle("Staff overview");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/api/staff/overview").then(setData).catch((err) => setError(err.message)); }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <LoadingSkeleton lines={5} />;
  const stats = [
    ["Pending requests", data.pending_assistance, "/staff/assistance"],
    ["Accepted", data.accepted_assistance, "/staff/assistance"],
    ["Resolved", data.resolved_assistance, "/staff/assistance"],
    ["Facility reports", data.pending_facility_reports, "/staff/reports"],
    ["Journeys needing review", data.journeys_needing_review, "/staff/facilities"],
    ["Journeys asking for help", data.active_journeys_requiring_assistance, "/staff/assistance"],
  ];
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Operations" title="What needs a person right now" lede="Counts come from the database for your institution." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {stats.map(([label, value, to]) => (
          <Link key={label} to={to} className="card p-5">
            <p className="text-slate-700">{label}</p>
            <p className="font-display text-5xl text-navy">{value}</p>
          </Link>
        ))}
      </div>
      <section className="grid gap-6 lg:grid-cols-2">
        <div>
          <h2 className="mb-3 font-display text-3xl text-navy">Open assistance</h2>
          <div className="space-y-3">
            {data.queue.length === 0 ? <p className="card p-5">No open or accepted requests.</p> : data.queue.map((item) => (
              <article key={item.id} className="card p-4">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-semibold capitalize">{humanize(item.request_type)}</h3>
                  <StatusBadge status={item.status} />
                </div>
                <p className="mt-2">{item.message}</p>
                <p className="mt-1 text-slate-600">{item.user_name} · {formatWhen(item.created_at)}</p>
              </article>
            ))}
          </div>
        </div>
        <div>
          <h2 className="mb-3 font-display text-3xl text-navy">Current disruptions</h2>
          <div className="space-y-3">
            {data.disruptions.length === 0 ? <p className="card p-5">No verified outages.</p> : data.disruptions.map((item) => <FacilityStatusCard key={item.id} facility={item} />)}
          </div>
        </div>
      </section>
    </div>
  );
}
