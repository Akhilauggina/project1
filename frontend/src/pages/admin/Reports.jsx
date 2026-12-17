import { useEffect, useState } from "react";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { formatWhen } from "../../utils";

export default function ReportsAdmin() {
  useTitle("Reports");
  const [analytics, setAnalytics] = useState(null);
  const [journeys, setJourneys] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => {
    Promise.all([api("/api/admin/analytics"), api("/api/admin/journeys")])
      .then(([stats, rows]) => { setAnalytics(stats); setJourneys(rows); })
      .catch((err) => setError(err.message));
  }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!analytics) return <LoadingSkeleton />;
  return (
    <div className="space-y-6">
      <PageHeader title="Reports" lede="Operational counts only. Personal access profiles are not included." />
      <div className="grid gap-4 md:grid-cols-3">
        <article className="card p-5"><p>Registered people</p><p className="font-display text-4xl">{analytics.users}</p></article>
        <article className="card p-5"><p>Completed journeys</p><p className="font-display text-4xl">{analytics.completed_journeys}</p></article>
        <article className="card p-5"><p>Verified step-free connections</p><p className="font-display text-4xl">{analytics.verified_step_free_connections}</p></article>
      </div>
      {journeys.length === 0 ? <p className="card p-5">No journeys have been stored.</p> : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[40rem] text-left">
            <caption className="sr-only">Journey metadata</caption>
            <thead>
              <tr className="border-b border-slate-200">
                <th className="py-3">Service</th><th>Institution</th><th>Status</th><th>Validation</th><th>When</th>
              </tr>
            </thead>
            <tbody>
              {journeys.map((row) => (
                <tr key={row.id} className="border-b border-slate-100">
                  <td className="py-3">{row.service_name}</td>
                  <td>{row.institution_name}</td>
                  <td><StatusBadge status={row.status} /></td>
                  <td><StatusBadge status={row.validation_status} /></td>
                  <td>{formatWhen(row.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
