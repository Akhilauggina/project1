import { useEffect, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { humanize } from "../../utils";

export default function Analytics() {
  useTitle("Analytics");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/api/admin/analytics").then(setData).catch((err) => setError(err.message)); }, []);
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <LoadingSkeleton lines={6} />;
  const journeyData = Object.entries(data.journeys_by_status).map(([name, value]) => ({ name: humanize(name), value }));
  const kindData = Object.entries(data.institutions_by_kind).map(([name, value]) => ({ name, value }));
  const cards = [
    ["People", data.users],
    ["Institutions", data.institutions],
    ["Journeys", data.journeys],
    ["Completed", data.completed_journeys],
    ["Active disruptions", data.active_disruptions],
    ["Open assistance", data.pending_assistance],
    ["Verified step-free links", data.verified_step_free_connections],
    ["Reports awaiting review", data.pending_reports],
  ];
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="From the database" title="What the sample system actually holds" lede="These figures are counted from stored records. Empty categories stay empty." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(([label, value]) => (
          <article key={label} className="card p-5">
            <p>{label}</p>
            <p className="font-display text-5xl text-navy">{value}</p>
          </article>
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <ChartCard title="Journeys by status" data={journeyData} />
        <ChartCard title="Institutions by kind" data={kindData} />
      </div>
    </div>
  );
}

function ChartCard({ title, data }) {
  return (
    <section className="card p-5">
      <h2 className="mb-4 font-display text-2xl text-navy">{title}</h2>
      {data.length === 0 ? <p>No records yet.</p> : (
        <>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data}>
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" fill="#115E59" radius={8} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <table className="sr-only">
            <caption>{title}</caption>
            <tbody>
              {data.map((row) => <tr key={row.name}><th>{row.name}</th><td>{row.value}</td></tr>)}
            </tbody>
          </table>
        </>
      )}
    </section>
  );
}
