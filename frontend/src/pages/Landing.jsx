import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, Hospital, Landmark, QrCode, ShieldCheck, Spline, Users } from "lucide-react";
import Logo from "../components/Logo";
import useTitle from "../hooks/useTitle";
import { api } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { homeFor } from "../utils";

const STEPS = [
  ["Tell us how you move", "Mandatory limits and preferences are stored separately. A shorter walk is not assumed to be the right walk."],
  ["Choose the service", "Registration, a consultation, a bank counter, or a certificate desk. The journey follows that service, not a generic map."],
  ["Review a route from the building records", "Connections carry distance, stairs, ramps, elevators, and a verification status. Unknown is shown as unknown."],
  ["Check in, then adapt", "QR checkpoints confirm a stop. If a verified facility changes, the journey is flagged instead of quietly keeping a broken route."],
];

export default function Landing() {
  useTitle("Every service. One accessible journey.");
  const { user } = useAuth();
  const [institutions, setInstitutions] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const destination = user ? homeFor(user.role) : "/register";

  useEffect(() => {
    api("/api/institutions", { auth: false })
      .then(setInstitutions)
      .catch((err) => setError(err.message))
      .finally(() => setLoaded(true));
  }, []);

  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-page items-center justify-between px-4 py-5 lg:px-8">
        <Logo />
        <nav className="flex items-center gap-2" aria-label="Public">
          <a className="btn btn-ghost" href="#how">How it works</a>
          <Link className="btn btn-primary" to={user ? destination : "/login"}>{user ? "Open app" : "Sign in"}</Link>
        </nav>
      </header>
      <main id="main">
        <section className="mx-auto grid max-w-page items-center gap-10 px-4 pb-16 pt-6 lg:grid-cols-12 lg:px-8">
          <div className="lg:col-span-6">
            <p className="eyebrow">AccessFlow · Your world, without unnecessary barriers.</p>
            <h1 className="mt-3 font-display text-5xl leading-tight text-navy md:text-6xl">Your journey. Your choices. Your independence.</h1>
            <p className="mt-5 max-w-xl text-xl text-slate-700">Plan a visit to a hospital, bank, or government office around the way you move. AccessFlow keeps the route tied to facility records, not to a guess.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link className="btn btn-accent" to={destination}>Start your journey</Link>
              <a className="btn btn-ghost" href="#places">See sample places</a>
            </div>
          </div>
          <div className="lg:col-span-6">
            <div className="card relative overflow-hidden p-4">
              <p className="px-2 pt-2 font-semibold text-navy">Entrance → service counter → destination</p>
              <svg viewBox="0 0 660 280" className="mt-2 h-auto w-full" role="img" aria-label="A sample route from an entrance, along a corridor, to a service counter and a destination room.">
                <rect x="20" y="30" width="620" height="220" rx="28" fill="#F7F8FA" />
                <rect x="48" y="78" width="110" height="90" rx="18" fill="#E9E5FF" />
                <rect x="250" y="58" width="130" height="70" rx="16" fill="#fff" stroke="#111827" />
                <rect x="470" y="150" width="140" height="70" rx="16" fill="#111827" />
                <path className="route-path" d="M48 190 C 150 190 170 78 270 78 C 370 78 390 168 500 132 C 560 116 590 96 610 96" />
                <circle className="route-traveler" r="8" fill="#111827" />
                <text x="60" y="130" fill="#111827" fontSize="16" fontFamily="Outfit, sans-serif">Entrance</text>
                <text x="268" y="100" fill="#111827" fontSize="16" fontFamily="Outfit, sans-serif">Counter</text>
                <text x="492" y="192" fill="#fff" fontSize="16" fontFamily="Outfit, sans-serif">Destination</text>
              </svg>
            </div>
          </div>
        </section>

        <section id="places" className="bg-white py-16">
          <div className="mx-auto max-w-page px-4 lg:px-8">
            <h2 className="font-display text-4xl text-navy">Three kinds of visit. One journey model.</h2>
            <p className="mt-3 max-w-2xl text-lg text-slate-700">Names below come from the sample database. They are fictional.</p>
            {error && <p role="alert" className="mt-4 rounded-2xl bg-rose-50 p-4 text-rose-900">{error}</p>}
            <div className="mt-8 grid gap-5 md:grid-cols-3">
              {["hospital", "bank", "government"].map((kind) => {
                const Icon = kind === "hospital" ? Hospital : kind === "bank" ? Landmark : Building2;
                const rows = institutions.filter((item) => item.kind === kind);
                return (
                  <article key={kind} className="rounded-card border border-slate-200 p-6">
                    <Icon aria-hidden="true" className="text-teal-ink" />
                    <h3 className="mt-4 font-display text-3xl capitalize text-navy">{kind === "government" ? "Government office" : kind}</h3>
                    {!loaded ? <p className="mt-3">Loading sample places.</p> : rows.length === 0 ? <p className="mt-3">No sample {kind} is loaded.</p> : rows.map((row) => (
                      <p key={row.id} className="mt-3 text-lg">{row.name}<span className="mt-1 block text-slate-600">{row.city}</span></p>
                    ))}
                  </article>
                );
              })}
            </div>
          </div>
        </section>

        <section id="how" className="mx-auto max-w-page px-4 py-16 lg:px-8">
          <h2 className="font-display text-4xl text-navy">How AccessFlow works</h2>
          <ol className="mt-8 grid gap-5 md:grid-cols-2">
            {STEPS.map(([title, copy], index) => (
              <li key={title} className="card p-6">
                <p className="font-display text-4xl text-teal-ink">{index + 1}</p>
                <h3 className="mt-2 font-display text-2xl text-navy">{title}</h3>
                <p className="mt-2 text-slate-700">{copy}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="bg-navy py-16 text-white">
          <div className="mx-auto grid max-w-page gap-8 px-4 lg:grid-cols-12 lg:px-8">
            <div className="lg:col-span-5">
              <h2 className="font-display text-4xl">Built around access, not decoration</h2>
              <p className="mt-4 text-lg text-slate-200">The product refuses to call a place accessible unless the facility record says so.</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:col-span-7">
              {[
                [ShieldCheck, "Constraints and preferences", "Step-free can be mandatory. A shorter route can be only a preference."],
                [Spline, "Routes from connections", "Stairs, ramps, elevators, surface, and verification are stored on each link."],
                [QrCode, "Checkpoints, not GPS", "A scan identifies a posted code. It does not track you through the building."],
                [Users, "People when the route breaks", "Staff can take an assistance request. Administrators verify facility changes."],
              ].map(([Icon, title, copy]) => (
                <article key={title} className="rounded-3xl bg-white/5 p-5">
                  <Icon aria-hidden="true" className="text-teal" />
                  <h3 className="mt-3 text-xl font-semibold">{title}</h3>
                  <p className="mt-2 text-slate-200">{copy}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto grid max-w-page gap-8 px-4 py-16 lg:grid-cols-2 lg:px-8">
          <div>
            <h2 className="font-display text-4xl text-navy">For staff and institutions</h2>
            <p className="mt-4 text-lg text-slate-700">Staff accept assistance requests and report what they see. Administrators verify those reports before routes change. Sample institutions can be edited in the studio.</p>
            <Link className="btn btn-primary mt-6" to="/login">Sign in to a demo role</Link>
          </div>
          <div className="card p-6">
            <h3 className="font-display text-2xl text-navy">What a route will not do</h3>
            <ul className="mt-4 space-y-3">
              <li>It will not mark an unknown toilet or waiting area as accessible.</li>
              <li>It will not keep using an elevator after an administrator verifies that it is unavailable.</li>
              <li>It will not offer an unverified corridor as a confirmed accessible route.</li>
            </ul>
          </div>
        </section>
      </main>
      <footer className="border-t border-slate-200 px-4 py-8">
        <div className="mx-auto flex max-w-page flex-wrap items-center justify-between gap-4 lg:px-4">
          <Logo />
          <p className="max-w-xl text-slate-600">Every service. One accessible journey. Sample data only — not a claim about a real hospital, bank, or government office.</p>
        </div>
      </footer>
    </div>
  );
}
