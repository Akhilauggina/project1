import { Link } from "react-router-dom";
import { Building2, Hospital, Landmark } from "lucide-react";
import StatusBadge from "./StatusBadge";

const ICONS = { hospital: Hospital, bank: Landmark, government: Building2 };

export default function InstitutionCard({ institution }) {
  const Icon = ICONS[institution.kind] || Building2;
  return (
    <article className="card flex h-full flex-col p-6">
      <div className="mb-4 flex items-start justify-between gap-3">
        <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-lavender text-navy">
          <Icon aria-hidden="true" />
        </span>
        <StatusBadge status="sample" />
      </div>
      <p className="font-semibold capitalize text-teal-ink">{institution.kind}</p>
      <h2 className="mt-1 font-display text-3xl text-navy">{institution.name}</h2>
      <p className="mt-2 flex-1 text-slate-700">{institution.summary}</p>
      <p className="mt-4 text-slate-700">{institution.address}, {institution.city}</p>
      <p className="mt-2 text-slate-700">
        {institution.verified_step_free_connections} verified step-free connections in the sample records.
        {institution.unknown_facilities > 0 ? ` ${institution.unknown_facilities} facilities are unknown and are not marked accessible.` : ""}
      </p>
      <div className="mt-5 flex flex-wrap gap-3">
        <Link className="btn btn-primary" to={`/app/institutions/${institution.id}`}>View</Link>
        <Link className="btn btn-ghost" to={`/app/plan?institution=${institution.id}`}>Plan a journey</Link>
      </div>
    </article>
  );
}
