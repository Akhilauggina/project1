import { useEffect, useState } from "react";
import FacilityStatusCard from "../../components/FacilityStatusCard";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatWhen, humanize } from "../../utils";

export default function FacilitiesAdmin() {
  useTitle("Facility disruptions");
  const toast = useToast();
  const [reports, setReports] = useState(null);
  const [board, setBoard] = useState(null);
  const [error, setError] = useState("");
  const load = () => Promise.all([api("/api/facility-reports"), api("/api/admin/disruptions")]).then(([reportRows, disruption]) => {
    setReports(reportRows);
    setBoard(disruption);
  }).catch((err) => setError(err.message));
  useEffect(() => { load(); }, []);

  const review = async (id, accept) => {
    try {
      await api(`/api/admin/facility-reports/${id}/verify`, { method: "POST", body: { accept } });
      toast.push(accept ? "Report verified. Affected journeys were rechecked." : "Report rejected. Routes were not changed.");
      load();
    } catch (err) {
      toast.push(err.message, "error");
    }
  };

  if (error) return <p role="alert">{error}</p>;
  if (!reports || !board) return <LoadingSkeleton />;
  const pending = reports.filter((row) => row.verification_status === "pending");
  const resolved = reports.filter((row) => row.verification_status === "verified" && row.status === "available");
  return (
    <div className="space-y-6">
      <PageHeader title="Disruptions" lede="Only a verified report changes the status the journey engine trusts." />
      <div className="grid gap-4 md:grid-cols-3">
        <article className="card p-5"><p>Pending reports</p><p className="font-display text-5xl">{pending.length}</p></article>
        <article className="card p-5"><p>Facilities not in a clear available state</p><p className="font-display text-5xl">{board.facilities.length}</p></article>
        <article className="card p-5"><p>Verified available again</p><p className="font-display text-5xl">{resolved.length}</p></article>
      </div>
      <section className="space-y-3">
        <h2 className="font-display text-3xl text-navy">Unverified reports</h2>
        {pending.length === 0 ? <p className="card p-5">No reports are waiting.</p> : pending.map((row) => (
          <article key={row.id} className="card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-display text-2xl text-navy">{row.location_name}</h3>
              <StatusBadge status="pending" />
            </div>
            <p className="mt-2">Staff observed: <strong className="capitalize">{humanize(row.status)}</strong>. Verified status is still <StatusBadge status={row.operational_status} />.</p>
            <p className="mt-2">{row.description}</p>
            <p className="mt-2 text-slate-600">{row.reported_by} · {formatWhen(row.created_at)}</p>
            <div className="mt-3 flex gap-2">
              <button className="btn btn-primary" onClick={() => review(row.id, true)}>Verify</button>
              <button className="btn btn-ghost" onClick={() => review(row.id, false)}>Reject</button>
            </div>
          </article>
        ))}
      </section>
      <section>
        <h2 className="mb-3 font-display text-3xl text-navy">Current facility records</h2>
        <div className="grid gap-3 md:grid-cols-2">
          {board.facilities.map((facility) => <FacilityStatusCard key={facility.location_id} facility={{ ...facility, operational_status: facility.operational_status, status_note: facility.status_note, status_updated_at: facility.status_updated_at }} />)}
        </div>
      </section>
    </div>
  );
}
