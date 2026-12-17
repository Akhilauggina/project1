import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import BuildingMap from "../../components/BuildingMap";
import JourneyTimeline from "../../components/JourneyTimeline";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import Modal from "../../components/Modal";
import ProgressIndicator from "../../components/ProgressIndicator";
import QRScanner from "../../components/QRScanner";
import SampleBanner from "../../components/SampleBanner";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";

export default function LiveJourney() {
  const { id } = useParams();
  const toast = useToast();
  const [journey, setJourney] = useState(null);
  const [map, setMap] = useState(null);
  const [error, setError] = useState("");
  const [scanner, setScanner] = useState(false);
  const [scanResult, setScanResult] = useState(null);
  const [assistOpen, setAssistOpen] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [speechNote, setSpeechNote] = useState("");
  const [busy, setBusy] = useState(false);
  useTitle(journey ? journey.service_name : "Live journey");

  const load = useCallback(async () => {
    try {
      const data = await api(`/api/journeys/${id}`);
      setJourney(data);
      setMap(await api(`/api/buildings/${data.building_id}/map`));
      setError("");
    } catch (err) {
      setError(err.message);
    }
  }, [id]);

  useEffect(() => {
    load();
    const timer = setInterval(load, 15000);
    return () => clearInterval(timer);
  }, [load]);

  if (error) return <p role="alert" className="rounded-2xl bg-rose-50 p-4 text-rose-900">{error}</p>;
  if (!journey) return <LoadingSkeleton lines={6} />;

  const current = journey.steps.find((step) => step.status === "current");
  const hint = journey.checkpoints?.find((item) => item.location_id === current?.location_id && item.active)?.code;
  const proposedIds = journey.proposed_route?.route_connection_ids || [];

  const speak = () => {
    const text = current?.instruction || journey.explanation;
    if (!window.speechSynthesis) {
      setSpeechNote("Speech output is not available on this device. The instruction above is the source of truth.");
      return;
    }
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(text));
    setSpeechNote("Playing the instruction. You can play it again.");
  };

  const confirm = async (code) => {
    setBusy(true);
    try {
      const result = await api(`/api/journeys/${journey.id}/progress`, { method: "POST", body: { checkpoint_code: code || null } });
      setJourney(result.journey);
      setScanResult(null);
      setScanner(false);
      toast.push(result.message);
    } catch (err) {
      toast.push(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const onDetect = async (code) => {
    try {
      const result = await api(`/api/journeys/${journey.id}/scan`, { method: "POST", body: { code } });
      setScanResult(result);
    } catch (err) {
      setScanResult({ valid: false, message: err.message });
    }
  };

  const accept = async () => {
    setBusy(true);
    try {
      setJourney(await api(`/api/journeys/${journey.id}/accept-reroute`, { method: "POST" }));
      toast.push("Updated route accepted.");
    } catch (err) {
      toast.push(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const sendAssistance = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      await api("/api/assistance", { method: "POST", body: { institution_id: journey.institution_id, journey_id: journey.id, request_type: data.get("type"), message: data.get("message") } });
      setAssistOpen(false);
      toast.push("Assistance request sent.");
    } catch (err) {
      toast.push(err.message, "error");
    }
  };

  const sendReport = async (event) => {
    event.preventDefault();
    const data = new FormData(event.target);
    try {
      const result = await api("/api/facility-reports", { method: "POST", body: { location_id: Number(data.get("location")), status: data.get("status"), description: data.get("description") } });
      setReportOpen(false);
      toast.push(result.notice);
    } catch (err) {
      toast.push(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <SampleBanner text={journey.disclaimer} />
      {journey.status === "needs_review" && (
        <section className="rounded-card border-l-8 border-amber-600 bg-amber-50 p-6">
          <h2 className="font-display text-3xl text-navy">Route update required</h2>
          <p className="mt-2 text-lg">{journey.disruption?.message || journey.explanation}</p>
          {journey.proposed_route ? (
            <div className="mt-4">
              <p>A verified alternative is ready. It is about {journey.proposed_route.total_distance_m} metres. {journey.proposed_route.uses_ramp ? "It uses a ramp." : ""} {journey.proposed_route.uses_elevator ? "It uses an elevator." : "It does not use the disrupted elevator."}</p>
              <button className="btn btn-primary mt-4" onClick={accept} disabled={busy}>Use this route</button>
            </div>
          ) : (
            <div className="mt-4">
              <p>The previous route is no longer valid, and no verified alternative is available. An inaccessible route will not be recommended.</p>
              <Link className="btn btn-primary mt-4" to={`/app/assistance?institution=${journey.institution_id}&type=route&journey=${journey.id}`}>Request staff assistance</Link>
            </div>
          )}
        </section>
      )}
      <section className="card p-6">
        <div className="flex flex-wrap items-center gap-2">
          <p className="eyebrow">{journey.institution_name}</p>
          <StatusBadge status={journey.status} />
          <StatusBadge status={journey.validation_status} />
        </div>
        <p className="mt-2 text-slate-700">Now: {current?.location_name || "Review the route"} · Next: {current?.title || journey.service_name}</p>
        <h1 className="mt-4 font-display text-4xl text-navy md:text-5xl">{current?.instruction || journey.explanation}</h1>
        {current?.facility_note && <p className="mt-3 font-semibold">{current.facility_note}</p>}
        <div className="mt-5 flex flex-wrap gap-3">
          <button className="btn btn-ghost" onClick={speak}>Play instruction</button>
          <button className="btn btn-ghost" onClick={speak}>Repeat</button>
        </div>
        {speechNote && <p className="mt-3">{speechNote}</p>}
        <div className="mt-6"><ProgressIndicator completed={journey.progress.completed} total={journey.progress.total} /></div>
        <div className="mt-6 flex flex-wrap gap-3">
          {journey.status === "planned" && <button className="btn btn-accent" onClick={async () => setJourney(await api(`/api/journeys/${journey.id}/start`, { method: "POST" }))}>Start journey</button>}
          {journey.status === "active" && <button className="btn btn-primary" onClick={() => confirm()} disabled={busy}>I have arrived</button>}
          {journey.status === "active" && <button className="btn btn-ghost" onClick={() => { setScanResult(null); setScanner(true); }}>Scan checkpoint</button>}
          <button className="btn btn-ghost" onClick={() => setAssistOpen(true)}>Request assistance</button>
          <button className="btn btn-ghost" onClick={() => setReportOpen(true)}>Report a problem</button>
        </div>
      </section>
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">{map && <BuildingMap map={map} routeConnectionIds={journey.route_connection_ids} proposedConnectionIds={proposedIds} activeLocationId={current?.location_id} invalid={journey.status === "needs_review"} />}</div>
        <div className="lg:col-span-5">
          <h2 className="mb-4 font-display text-3xl text-navy">Route list</h2>
          <JourneyTimeline steps={journey.steps} />
        </div>
      </div>
      <Modal open={scanner} title="Scan a checkpoint" onClose={() => setScanner(false)}>
        {!scanResult && <QRScanner onDetect={onDetect} hint={hint} />}
        {scanResult && (
          <div>
            <p className="text-lg">{scanResult.message}</p>
            {scanResult.matches_current_step && <button className="btn btn-primary mt-4" onClick={() => confirm(scanResult.code)}>Confirm arrival</button>}
            <button className="btn btn-ghost mt-3" onClick={() => setScanResult(null)}>Scan again</button>
          </div>
        )}
      </Modal>
      <Modal open={assistOpen} title="Request assistance" onClose={() => setAssistOpen(false)}>
        <form className="space-y-3" onSubmit={sendAssistance}>
          <label className="block font-semibold" htmlFor="help-type">Type</label>
          <select id="help-type" name="type" className="field" defaultValue="route">
            <option value="entrance">Entrance assistance</option>
            <option value="counter">Help reaching a service counter</option>
            <option value="waiting">Accessible waiting arrangements</option>
            <option value="route">Help locating an accessible route</option>
            <option value="other">Other</option>
          </select>
          <label className="block font-semibold" htmlFor="help-message">What do you need?</label>
          <textarea id="help-message" name="message" className="field min-h-28 py-3" minLength={10} required defaultValue={message} onChange={(event) => setMessage(event.target.value)} />
          <button className="btn btn-primary" type="submit">Send request</button>
        </form>
      </Modal>
      <Modal open={reportOpen} title="Report a problem" onClose={() => setReportOpen(false)}>
        <form className="space-y-3" onSubmit={sendReport}>
          <label className="block font-semibold" htmlFor="problem-location">Location on this journey</label>
          <select id="problem-location" name="location" className="field" required>
            {journey.route_location_ids?.map((locationId) => {
              const step = journey.steps.find((item) => item.location_id === locationId);
              return <option key={locationId} value={locationId}>{step?.location_name || locationId}</option>;
            })}
          </select>
          <label className="block font-semibold" htmlFor="problem-status">What is happening?</label>
          <select id="problem-status" name="status" className="field" defaultValue="temporarily_unavailable">
            <option value="temporarily_unavailable">Temporarily unavailable</option>
            <option value="restricted">Restricted</option>
            <option value="under_maintenance">Under maintenance</option>
            <option value="unknown">Unknown</option>
          </select>
          <label className="block font-semibold" htmlFor="problem-description">Description</label>
          <textarea id="problem-description" name="description" className="field min-h-28 py-3" minLength={8} required />
          <p>Your report stays pending until an administrator verifies it. It does not change routes by itself.</p>
          <button className="btn btn-primary" type="submit">Submit report</button>
        </form>
      </Modal>
    </div>
  );
}
