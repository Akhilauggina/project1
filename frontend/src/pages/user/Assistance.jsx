import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import EmptyState from "../../components/EmptyState";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatWhen, humanize } from "../../utils";

export default function Assistance() {
  useTitle("Assistance");
  const toast = useToast();
  const [params] = useSearchParams();
  const [institutions, setInstitutions] = useState([]);
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");

  const load = () => Promise.all([api("/api/institutions"), api("/api/assistance")]).then(([places, requests]) => {
    setInstitutions(places);
    setRows(requests);
  }).catch((err) => setError(err.message));
  useEffect(() => { load(); }, []);

  const submit = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    const message = String(data.get("message") || "");
    if (message.trim().length < 10) {
      setFormError("Describe what you need in at least 10 characters.");
      return;
    }
    setFormError("");
    try {
      await api("/api/assistance", {
        method: "POST",
        body: {
          institution_id: Number(data.get("institution")),
          journey_id: data.get("journey") ? Number(data.get("journey")) : null,
          request_type: data.get("type"),
          message,
        },
      });
      event.target.reset();
      toast.push("Request sent to staff.");
      load();
    } catch (err) {
      setFormError(err.message);
    }
  };

  const cancel = async (id) => {
    await api(`/api/assistance/${id}/cancel`, { method: "POST" });
    load();
  };

  if (error) return <p role="alert">{error}</p>;
  if (!rows) return <LoadingSkeleton />;
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <form className="card space-y-4 p-6 lg:col-span-5" onSubmit={submit}>
        <PageHeader title="Ask for help" lede="Staff at the institution can accept the request and reply." />
        {formError && <p role="alert" className="font-semibold text-rose-800">{formError}</p>}
        <label className="block font-semibold" htmlFor="institution">Institution</label>
        <select id="institution" name="institution" className="field" defaultValue={params.get("institution") || institutions[0]?.id} required>
          {institutions.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <label className="block font-semibold" htmlFor="type">Request type</label>
        <select id="type" name="type" className="field" defaultValue={params.get("type") || "route"}>
          <option value="entrance">Entrance assistance</option>
          <option value="counter">Help reaching a service counter</option>
          <option value="waiting">Accessible waiting arrangements</option>
          <option value="route">Help locating an accessible route</option>
          <option value="other">Other</option>
        </select>
        <input type="hidden" name="journey" value={params.get("journey") || ""} />
        <label className="block font-semibold" htmlFor="message">Message</label>
        <textarea id="message" name="message" className="field min-h-32 py-3" required minLength={10} />
        <button className="btn btn-primary" type="submit">Submit request</button>
      </form>
      <section className="space-y-4 lg:col-span-7">
        <h2 className="font-display text-3xl text-navy">Your requests</h2>
        {rows.length === 0 ? <EmptyState title="No requests yet" message="When you ask for help, the status will stay here." /> : rows.map((row) => (
          <article key={row.id} className="card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-xl font-semibold capitalize">{humanize(row.request_type)}</h3>
              <StatusBadge status={row.status} />
            </div>
            <p className="mt-2">{row.message}</p>
            <p className="mt-2 text-slate-700">{row.institution_name} · {formatWhen(row.created_at)}</p>
            {row.response && <p className="mt-3 rounded-2xl bg-teal-mist p-3">Staff: {row.response}</p>}
            {row.status !== "resolved" && row.status !== "cancelled" && <button className="btn btn-ghost mt-3" onClick={() => cancel(row.id)}>Cancel request</button>}
          </article>
        ))}
      </section>
    </div>
  );
}
