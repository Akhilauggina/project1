import { useEffect, useState } from "react";
import AlertCard from "../../components/AlertCard";
import EmptyState from "../../components/EmptyState";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";

export default function Notifications() {
  useTitle("Notifications");
  const [rows, setRows] = useState(null);
  const [filter, setFilter] = useState("all");
  const [error, setError] = useState("");
  const load = () => api("/api/notifications").then(setRows).catch((err) => setError(err.message));
  useEffect(() => { load(); }, []);
  const mark = async (id) => {
    await api(`/api/notifications/${id}/read`, { method: "POST" });
    load();
  };
  const markAll = async () => {
    await api("/api/notifications/read-all", { method: "POST" });
    load();
  };
  if (error) return <p role="alert">{error}</p>;
  if (!rows) return <LoadingSkeleton />;
  const visible = rows.filter((row) => filter === "all" || (filter === "unread" ? !row.read : row.kind === filter));
  return (
    <div>
      <PageHeader title="Notifications" lede="Route changes and assistance updates stay here." actions={<button className="btn btn-ghost" onClick={markAll}>Mark all read</button>} />
      <div className="mb-5 flex flex-wrap gap-2">
        {["all", "unread", "disruption", "assistance"].map((value) => (
          <button key={value} className={`min-h-11 rounded-full px-4 font-semibold capitalize ${filter === value ? "bg-navy text-white" : "bg-white"}`} onClick={() => setFilter(value)}>{value}</button>
        ))}
      </div>
      {visible.length === 0 ? <EmptyState title="No notifications" message="When a verified facility change affects your journey, it will appear here." /> : (
        <div className="space-y-4">
          {visible.map((row) => (
            <div key={row.id}>
              <AlertCard alert={row} />
              {!row.read && <button className="btn btn-ghost mt-2" onClick={() => mark(row.id)}>Mark read</button>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
