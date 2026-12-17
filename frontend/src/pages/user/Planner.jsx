import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import BuildingMap from "../../components/BuildingMap";
import JourneyTimeline from "../../components/JourneyTimeline";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import SampleBanner from "../../components/SampleBanner";
import ServiceCard from "../../components/ServiceCard";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { validationCopy } from "../../utils";

const LABELS = ["Place", "Service", "Profile", "Prepare", "Generate", "Review", "Start"];

export default function Planner() {
  useTitle("Journey planner");
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [step, setStep] = useState(1);
  const [institutions, setInstitutions] = useState([]);
  const [institution, setInstitution] = useState(null);
  const [service, setService] = useState(null);
  const [profile, setProfile] = useState(null);
  const [plan, setPlan] = useState(null);
  const [map, setMap] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([api("/api/institutions"), api("/api/profile")])
      .then(async ([rows, prof]) => {
        setInstitutions(rows);
        setProfile(prof);
        const preset = params.get("institution");
        if (preset) {
          const detail = await api(`/api/institutions/${preset}`);
          setInstitution(detail);
          setStep(2);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [params]);

  const chooseInstitution = async (row) => {
    setBusy(true);
    try {
      const detail = await api(`/api/institutions/${row.id}`);
      setInstitution(detail);
      setService(null);
      setPlan(null);
      setStep(2);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const generate = async () => {
    setStep(5);
    setBusy(true);
    setError("");
    try {
      const result = await api("/api/journeys/generate", { method: "POST", body: { institution_id: institution.id, service_id: service.id } });
      setPlan(result);
      if (result.building_id) setMap(await api(`/api/buildings/${result.building_id}/map`));
      setStep(6);
    } catch (err) {
      setError(err.message);
      setStep(4);
    } finally {
      setBusy(false);
    }
  };

  const start = async () => {
    setStep(7);
    setBusy(true);
    try {
      const created = await api("/api/journeys", { method: "POST", body: { institution_id: institution.id, service_id: service.id } });
      const started = await api(`/api/journeys/${created.id}/start`, { method: "POST" });
      navigate(`/app/journey/${started.id}`);
    } catch (err) {
      setError(err.message);
      setStep(6);
      setBusy(false);
    }
  };

  if (loading) return <LoadingSkeleton lines={5} />;

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Journey planner" title="Build a visit that matches your profile" lede="The route is generated on the server from your saved preferences and the building graph." />
      <ol className="flex gap-2 overflow-x-auto pb-2" aria-label="Planner steps">
        {LABELS.map((label, index) => (
          <li key={label} className={`min-w-28 rounded-2xl px-3 py-2 text-center font-semibold ${step === index + 1 ? "bg-navy text-white" : "bg-white text-navy"}`} aria-current={step === index + 1 ? "step" : undefined}>
            {index + 1}. {label}
          </li>
        ))}
      </ol>
      {error && <p role="alert" className="rounded-2xl bg-rose-50 p-4 text-rose-900">{error}</p>}
      {step === 1 && (
        <div className="grid gap-4 md:grid-cols-3">
          {institutions.map((row) => (
            <button key={row.id} className="card p-5 text-left" onClick={() => chooseInstitution(row)} disabled={busy}>
              <p className="font-semibold capitalize text-teal-ink">{row.kind}</p>
              <h2 className="font-display text-3xl text-navy">{row.name}</h2>
              <p className="mt-2">{row.city}</p>
            </button>
          ))}
        </div>
      )}
      {step === 2 && institution && (
        <div className="space-y-4">
          <SampleBanner text={institution.disclaimer} />
          <h2 className="font-display text-3xl text-navy">{institution.name}</h2>
          <div className="grid gap-4 md:grid-cols-2">
            {institution.services.map((item) => (
              <ServiceCard key={item.id} service={item} selected={service?.id === item.id} onSelect={(value) => { setService(value); setStep(3); }} />
            ))}
          </div>
        </div>
      )}
      {step === 3 && profile && (
        <section className="card p-6">
          <h2 className="font-display text-3xl text-navy">Your saved profile</h2>
          <ul className="mt-4 space-y-2 text-lg">
            <li>{profile.step_free_only ? "Step-free routes are mandatory." : "Step-free is not mandatory."}</li>
            <li>{profile.avoid_stairs_mandatory ? "Avoiding stairs is mandatory." : profile.avoid_stairs ? "Stairs are a preference to avoid." : "Stairs are allowed."}</li>
            <li>{profile.prefer_elevators ? "Elevators are preferred." : "Elevators are not preferred."} {profile.prefer_ramps ? "Ramps are preferred." : ""}</li>
            <li>{profile.minimize_walking ? "Shorter routes are preferred." : "Shorter distance is not the priority."}</li>
          </ul>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link className="btn btn-ghost" to="/app/profile">Edit profile</Link>
            <button className="btn btn-primary" onClick={() => setStep(4)}>Use this profile</button>
          </div>
        </section>
      )}
      {step === 4 && service && (
        <section className="card p-6">
          <h2 className="font-display text-3xl text-navy">{service.name}</h2>
          <p className="mt-3 text-lg">{service.instructions}</p>
          <h3 className="mt-5 font-semibold">What to bring</h3>
          <ul className="mt-2 list-disc pl-5">
            {(service.documents || []).map((doc) => <li key={doc}>{doc}</li>)}
          </ul>
          <button className="btn btn-accent mt-6" onClick={generate}>Generate a route</button>
        </section>
      )}
      {step === 5 && <LoadingSkeleton lines={4} />}
      {step >= 6 && plan && (
        <div className="grid gap-6 lg:grid-cols-12">
          <section className="space-y-4 lg:col-span-5">
            <div className="card p-5">
              <StatusBadge status={plan.validation_status} />
              <p className="mt-3 text-lg">{plan.explanation || validationCopy(plan.validation_status)}</p>
              <p className="mt-2">About {plan.total_distance_m} metres, from the sample building data.</p>
              {plan.warnings?.map((warning) => <p key={warning} className="mt-2 font-semibold">{warning}</p>)}
              {plan.notes?.map((note) => <p key={note} className="mt-2">{note}</p>)}
            </div>
            <JourneyTimeline steps={plan.steps} />
            {plan.can_start ? (
              <button className="btn btn-accent" onClick={start} disabled={busy}>{busy ? "Starting…" : "Confirm and start"}</button>
            ) : (
              <Link className="btn btn-primary" to={`/app/assistance?institution=${institution.id}&type=route`}>Request staff help</Link>
            )}
          </section>
          <section className="lg:col-span-7">
            {map ? <BuildingMap map={map} routeConnectionIds={plan.route_connection_ids || []} /> : <LoadingSkeleton />}
          </section>
        </div>
      )}
    </div>
  );
}
