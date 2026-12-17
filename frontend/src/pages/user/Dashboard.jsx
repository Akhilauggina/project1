import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AlertCard from "../../components/AlertCard";
import EmptyState from "../../components/EmptyState";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import ProgressIndicator from "../../components/ProgressIndicator";
import SampleBanner from "../../components/SampleBanner";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { formatWhen, greeting } from "../../utils";

export default function Dashboard() {
  useTitle("Dashboard");
  const { user } = useAuth();
  const [state, setState] = useState({ loading: true, error: "", journeys: [], notes: [], profile: null, assistance: [] });

  const load = () => {
    setState((current) => ({ ...current, loading: true, error: "" }));
    Promise.all([api("/api/journeys"), api("/api/notifications"), api("/api/profile"), api("/api/assistance")])
      .then(([journeys, notes, profile, assistance]) => setState({ loading: false, error: "", journeys, notes, profile, assistance }))
      .catch((err) => setState({ loading: false, error: err.message, journeys: [], notes: [], profile: null, assistance: [] }));
  };
  useEffect(load, []);

  if (state.loading) return <LoadingSkeleton lines={5} />;
  if (state.error) return <p role="alert" className="rounded-2xl bg-rose-50 p-4 text-rose-900">{state.error} <button className="btn btn-ghost ml-3" onClick={load}>Retry</button></p>;

  const active = state.journeys.find((item) => item.status === "active" || item.status === "needs_review");
  const upcoming = state.journeys.filter((item) => item.status === "planned");
  const alerts = state.notes.filter((item) => !item.read).slice(0, 2);
  const activity = [
    ...state.journeys.slice(0, 3).map((item) => ({ id: `j-${item.id}`, text: `${item.service_name} at ${item.institution_name}`, when: item.created_at, status: item.status })),
    ...state.assistance.slice(0, 2).map((item) => ({ id: `a-${item.id}`, text: `Assistance: ${item.message}`, when: item.created_at, status: item.status })),
  ].sort((a, b) => new Date(b.when) - new Date(a.when)).slice(0, 4);

  return (
    <div className="space-y-6">
      <SampleBanner />
      <PageHeader eyebrow={greeting()} title={`${user?.full_name?.split(" ")[0] || "Hello"}, where do you need to go?`} lede="Start from a service, not from a pin on a street map." actions={<Link className="btn btn-accent" to="/app/plan">Start a journey</Link>} />
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="card p-6 lg:col-span-7">
          <h2 className="font-display text-3xl text-navy">Current journey</h2>
          {active ? (
            <div className="mt-4">
              <div className="flex flex-wrap items-center gap-2">
                <p className="text-xl font-semibold">{active.service_name}</p>
                <StatusBadge status={active.status} />
              </div>
              <p className="mt-1 text-slate-700">{active.institution_name}</p>
              <div className="mt-4"><ProgressIndicator completed={active.progress.completed} total={active.progress.total} /></div>
              <Link className="btn btn-primary mt-5" to={`/app/journey/${active.id}`}>{active.status === "needs_review" ? "Review route update" : "Continue journey"}</Link>
            </div>
          ) : (
            <div className="mt-4">
              <p>No journey is in progress.</p>
              <Link className="btn btn-primary mt-4" to="/app/discover">Discover a place</Link>
            </div>
          )}
        </section>
        <section className="card bg-lavender p-6 lg:col-span-5">
          <h2 className="font-display text-3xl text-navy">Access profile</h2>
          {state.profile && (
            <ul className="mt-4 space-y-2">
              <li>{state.profile.step_free_only ? "Step-free routes are mandatory." : "Step-free routes are optional."}</li>
              <li>{state.profile.avoid_stairs_mandatory ? "Stairs are excluded." : state.profile.avoid_stairs ? "Stairs are avoided when another route fits." : "Stairs are allowed."}</li>
              <li>{state.profile.prefer_elevators ? "Elevators are preferred." : "Elevators are not preferred."}</li>
              <li>{state.profile.minimize_walking ? "Shorter walks are preferred." : "Distance is not the main priority."}</li>
            </ul>
          )}
          <Link className="btn btn-ghost mt-5" to="/app/profile">Edit profile</Link>
        </section>
        <section className="space-y-4 lg:col-span-7">
          <h2 className="font-display text-3xl text-navy">Upcoming</h2>
          {upcoming.length === 0 ? <EmptyState title="Nothing planned yet" message="A planned journey will wait here until you start it." action={<Link className="btn btn-primary" to="/app/plan">Plan one</Link>} /> : upcoming.map((item) => (
            <article key={item.id} className="card flex flex-wrap items-center justify-between gap-3 p-5">
              <div>
                <h3 className="text-xl font-semibold">{item.service_name}</h3>
                <p>{item.institution_name} · {formatWhen(item.created_at)}</p>
              </div>
              <Link className="btn btn-primary" to={`/app/journey/${item.id}`}>Open</Link>
            </article>
          ))}
        </section>
        <section className="space-y-4 lg:col-span-5">
          <h2 className="font-display text-3xl text-navy">Needs attention</h2>
          {alerts.length === 0 ? <p className="card p-5">No unread facility or assistance alerts.</p> : alerts.map((alert) => <AlertCard key={alert.id} alert={alert} />)}
          <h2 className="font-display text-3xl text-navy">Recent activity</h2>
          {activity.length === 0 ? <p className="card p-5">Activity appears after you plan a journey or request help.</p> : (
            <ul className="card divide-y divide-slate-100">
              {activity.map((item) => (
                <li key={item.id} className="flex items-start justify-between gap-3 p-4">
                  <span>{item.text}</span>
                  <StatusBadge status={item.status} />
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
