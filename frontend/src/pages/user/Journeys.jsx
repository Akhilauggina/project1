import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../../components/EmptyState";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import ProgressIndicator from "../../components/ProgressIndicator";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { formatWhen } from "../../utils";

export default function Journeys() {
  useTitle("My journeys");
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("all");
  useEffect(() => {
    api("/api/journeys").then(setRows).catch((err) => setError(err.message));
  }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!rows) return <LoadingSkeleton />;
  const visible = rows.filter((row) => filter === "all" || row.status === filter);
  return (
    <div>
      <PageHeader title="My journeys" lede="Progress is stored with your account." />
      <div className="mb-5 flex flex-wrap gap-2" role="tablist" aria-label="Journey status">
        {["all", "planned", "active", "needs_review", "completed"].map((value) => (
          <button key={value} className={`min-h-11 rounded-full px-4 font-semibold capitalize ${filter === value ? "bg-navy text-white" : "bg-white"}`} onClick={() => setFilter(value)}>{value.replaceAll("_", " ")}</button>
        ))}
      </div>
      {visible.length === 0 ? <EmptyState title="No journeys in this view" message="Plan a visit and it will be saved here." action={<Link className="btn btn-primary" to="/app/plan">Plan a journey</Link>} /> : (
        <div className="space-y-4">
          {visible.map((row) => (
            <article key={row.id} className="card p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-display text-3xl text-navy">{row.service_name}</h2>
                  <p>{row.institution_name} · {formatWhen(row.created_at)}</p>
                </div>
                <StatusBadge status={row.status} />
              </div>
              <div className="mt-4"><ProgressIndicator completed={row.progress.completed} total={row.progress.total} /></div>
              <Link className="btn btn-primary mt-4" to={`/app/journey/${row.id}`}>Open</Link>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
