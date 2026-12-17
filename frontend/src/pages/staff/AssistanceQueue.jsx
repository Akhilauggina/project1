import { useEffect, useState } from "react";
import EmptyState from "../../components/EmptyState";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatWhen, humanize } from "../../utils";

const COLUMNS = ["open", "accepted", "resolved"];

export default function AssistanceQueue() {
  useTitle("Assistance requests");
  const toast = useToast();
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [responses, setResponses] = useState({});
  const load = () => api("/api/assistance").then(setRows).catch((err) => setError(err.message));
  useEffect(() => { load(); }, []);

  const update = async (id, status) => {
    const response = responses[id] || "";
    if (status === "resolved" && response.trim().length < 2) {
      toast.push("Add a response before resolving.", "error");
      return;
    }
    try {
      await api(`/api/assistance/${id}`, { method: "PATCH", body: { status, response } });
      toast.push(`Request marked ${status}.`);
      load();
    } catch (err) {
      toast.push(err.message, "error");
    }
  };

  if (error) return <p role="alert">{error}</p>;
  if (!rows) return <LoadingSkeleton />;
  return (
    <div>
      <PageHeader title="Assistance requests" lede="Accept a request, reply, and resolve it. The user sees the same status." />
      {rows.length === 0 ? <EmptyState title="Queue is clear" message="User requests for your institution will land here." /> : (
        <div className="grid gap-4 lg:grid-cols-3">
          {COLUMNS.map((status) => (
            <section key={status} aria-label={status}>
              <h2 className="mb-3 font-display text-2xl capitalize text-navy">{status}</h2>
              <div className="space-y-3">
                {rows.filter((row) => row.status === status).map((row) => (
                  <article key={row.id} className="card p-4">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="font-semibold capitalize">{humanize(row.request_type)}</h3>
                      <StatusBadge status={row.status} />
                    </div>
                    <p className="mt-2">{row.user_name}</p>
                    <p className="mt-1">{row.message}</p>
                    <p className="mt-1 text-slate-600">{row.institution_name} · {formatWhen(row.created_at)}</p>
                    {row.response && <p className="mt-2 rounded-2xl bg-teal-mist p-2">{row.response}</p>}
                    {status !== "resolved" && (
                      <>
                        <label className="mt-3 block font-semibold" htmlFor={`reply-${row.id}`}>Response</label>
                        <textarea id={`reply-${row.id}`} className="field mt-1 min-h-24 py-3" value={responses[row.id] || ""} onChange={(event) => setResponses({ ...responses, [row.id]: event.target.value })} />
                        <div className="mt-3 flex flex-wrap gap-2">
                          {status === "open" && <button className="btn btn-primary" onClick={() => update(row.id, "accepted")}>Accept</button>}
                          <button className="btn btn-ghost" onClick={() => update(row.id, "resolved")}>Resolve</button>
                        </div>
                      </>
                    )}
                  </article>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
