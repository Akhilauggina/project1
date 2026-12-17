import { useEffect, useState } from "react";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import PageHeader from "../../components/PageHeader";
import PreferenceToggle from "../../components/PreferenceToggle";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";

const EMPTY = {
  stepFree: "off",
  stairs: "prefer",
  ramps: "on",
  elevators: "on",
  walking: "off",
  standing: "off",
  waiting: "on",
  assistance: "off",
  notes: "",
};

function fromApi(profile) {
  return {
    stepFree: profile.step_free_only ? "mandatory" : "off",
    stairs: profile.step_free_only || profile.avoid_stairs_mandatory ? "mandatory" : profile.avoid_stairs ? "prefer" : "off",
    ramps: profile.prefer_ramps ? "on" : "off",
    elevators: profile.prefer_elevators ? "on" : "off",
    walking: profile.minimize_walking ? "on" : "off",
    standing: profile.avoid_long_standing ? "on" : "off",
    waiting: profile.prefer_accessible_waiting ? "on" : "off",
    assistance: profile.staff_assistance ? "on" : "off",
    notes: profile.notes || "",
  };
}

export default function Profile() {
  useTitle("Accessibility profile");
  const toast = useToast();
  const [form, setForm] = useState(EMPTY);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notesError, setNotesError] = useState("");

  useEffect(() => {
    api("/api/profile").then((profile) => setForm(fromApi(profile))).catch((err) => setError(err.message)).finally(() => setLoading(false));
  }, []);

  const save = async (event) => {
    event.preventDefault();
    if (form.notes.length > 500) {
      setNotesError("Keep notes under 500 characters.");
      return;
    }
    setNotesError("");
    const stepFree = form.stepFree === "mandatory";
    try {
      const saved = await api("/api/profile", {
        method: "PUT",
        body: {
          step_free_only: stepFree,
          avoid_stairs: stepFree || form.stairs !== "off",
          avoid_stairs_mandatory: stepFree || form.stairs === "mandatory",
          prefer_ramps: form.ramps === "on",
          prefer_elevators: form.elevators === "on",
          minimize_walking: form.walking === "on",
          avoid_long_standing: form.standing === "on",
          prefer_accessible_waiting: form.waiting === "on",
          staff_assistance: form.assistance === "on",
          notes: form.notes,
        },
      });
      setForm(fromApi(saved));
      toast.push("Profile saved. The next journey will use it.");
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) return <LoadingSkeleton />;
  return (
    <form className="space-y-4" onSubmit={save}>
      <PageHeader eyebrow="Access profile" title="How should a route treat you?" lede="Mandatory choices remove connections. Preferences only change which valid route is chosen." />
      {error && <p role="alert" className="rounded-2xl bg-rose-50 p-4 text-rose-900">{error}</p>}
      <PreferenceToggle name="step-free" label="Step-free routes only" hint="When this is mandatory, stairs are excluded." value={form.stepFree} onChange={(value) => setForm({ ...form, stepFree: value, stairs: value === "mandatory" ? "mandatory" : form.stairs })} options={[{ value: "off", label: "Off" }, { value: "mandatory", label: "Mandatory" }]} />
      <PreferenceToggle name="stairs" label="Avoid stairs" hint={form.stepFree === "mandatory" ? "Locked on because step-free routes are mandatory." : "Prefer keeps stairs available but costly. Mandatory removes them."} value={form.stepFree === "mandatory" ? "mandatory" : form.stairs} onChange={(value) => form.stepFree !== "mandatory" && setForm({ ...form, stairs: value })} options={[{ value: "off", label: "Off" }, { value: "prefer", label: "Preference" }, { value: "mandatory", label: "Mandatory" }]} />
      <PreferenceToggle name="ramps" label="Prefer ramps" value={form.ramps} onChange={(value) => setForm({ ...form, ramps: value })} options={[{ value: "off", label: "Off" }, { value: "on", label: "Preference" }]} />
      <PreferenceToggle name="elevators" label="Prefer elevators" value={form.elevators} onChange={(value) => setForm({ ...form, elevators: value })} options={[{ value: "off", label: "Off" }, { value: "on", label: "Preference" }]} />
      <PreferenceToggle name="walking" label="Minimize walking distance" hint="Among routes that meet your requirements, choose the shorter one." value={form.walking} onChange={(value) => setForm({ ...form, walking: value })} options={[{ value: "off", label: "Off" }, { value: "on", label: "Preference" }]} />
      <PreferenceToggle name="standing" label="Avoid long standing" hint="This adds a note to ask about seating. It does not invent a seat that is not in the records." value={form.standing} onChange={(value) => setForm({ ...form, standing: value })} options={[{ value: "off", label: "Off" }, { value: "on", label: "Preference" }]} />
      <PreferenceToggle name="waiting" label="Prefer accessible waiting areas" value={form.waiting} onChange={(value) => setForm({ ...form, waiting: value })} options={[{ value: "off", label: "Off" }, { value: "on", label: "Preference" }]} />
      <PreferenceToggle name="assistance" label="Optional staff assistance" value={form.assistance} onChange={(value) => setForm({ ...form, assistance: value })} options={[{ value: "off", label: "Off" }, { value: "on", label: "Request" }]} />
      <div className="card p-5">
        <label className="font-display text-2xl text-navy" htmlFor="notes">Notes</label>
        <textarea id="notes" className={`field mt-3 min-h-28 py-3 ${notesError ? "field-error" : ""}`} value={form.notes} onChange={(event) => setForm({ ...form, notes: event.target.value })} aria-invalid={Boolean(notesError)} />
        {notesError && <p className="mt-2 font-semibold text-rose-800">{notesError}</p>}
      </div>
      <button className="btn btn-primary" type="submit">Save profile</button>
    </form>
  );
}
