import { useEffect, useState } from "react";
import EmptyState from "../../components/EmptyState";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { formatWhen, humanize } from "../../utils";

export default function Reports() {
  useTitle("Facility reports");
  const [rows, setRows] = useState(null);
  const [filter, setFilter] = useState("all");
  const [error, setError] = useState("");
  useEffect(() => { api("/api/facility-reports").then(setRows).catch((err) => setError(err.message)); }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!rows) return <LoadingSkeleton />;
  const visible = rows.filter((row) => filter === "all" || row.verification_status === filter);
  return (
    <div>
      <PageHeader title="Accessibility reports" lede="Staff-reported status is separate from the verified facility status used by routes." />
      <div className="mb-4 flex flex-wrap gap-2">
        {["all", "pending", "verified", "rejected"].map((value) => (
          <button key={value} className={`min-h-11 rounded-full px-4 font-semibold capitalize ${filter === value ? "bg-navy text-white" : "bg-white"}`} onClick={() => setFilter(value)}>{value}</button>
        ))}
      </div>
      {visible.length === 0 ? <EmptyState title="No reports" message="Submit a facility condition from the status page." /> : (
        <div className="space-y-3">
          {visible.map((row) => (
            <article key={row.id} className="card p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-display text-2xl text-navy">{row.location_name}</h2>
                <StatusBadge status={row.verification_status} />
              </div>
              <p className="mt-2">Reported as <strong className="capitalize">{humanize(row.status)}</strong>. Current verified status: <StatusBadge status={row.operational_status} /></p>
              <p className="mt-2">{row.description}</p>
              <p className="mt-2 text-slate-600">By {row.reported_by} ({row.reported_by_role}) · {formatWhen(row.created_at)}</p>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
