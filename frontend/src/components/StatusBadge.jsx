import { AlertTriangle, Check, CircleHelp, PauseCircle, ShieldQuestion, Wrench, X } from "lucide-react";
import { humanize } from "../utils";

const MAP = {
  available: { label: "Available", icon: Check, className: "bg-teal-mist text-teal-deep" },
  temporarily_unavailable: { label: "Temporarily unavailable", icon: X, className: "bg-rose-50 text-rose-900" },
  restricted: { label: "Restricted", icon: PauseCircle, className: "bg-amber-50 text-amber-950" },
  under_maintenance: { label: "Under maintenance", icon: Wrench, className: "bg-slate-200 text-navy" },
  unknown: { label: "Unknown", icon: CircleHelp, className: "bg-slate-100 text-slate-800" },
  verified: { label: "Verified", icon: Check, className: "bg-teal-mist text-teal-deep" },
  unverified: { label: "Unverified", icon: ShieldQuestion, className: "bg-lavender text-lavender-ink" },
  verified_accessible: { label: "Verified route", icon: Check, className: "bg-teal-mist text-teal-deep" },
  verified_with_unknowns: { label: "Unknown conditions", icon: CircleHelp, className: "bg-slate-100 text-slate-800" },
  no_verified_route: { label: "No verified route", icon: AlertTriangle, className: "bg-amber-50 text-amber-950" },
  no_route: { label: "No route", icon: X, className: "bg-rose-50 text-rose-900" },
  current: { label: "Current", icon: Check, className: "bg-navy text-white" },
  planned: { label: "Planned", icon: CircleHelp, className: "bg-lavender text-lavender-ink" },
  active: { label: "In progress", icon: Check, className: "bg-teal-mist text-teal-deep" },
  needs_review: { label: "Needs review", icon: AlertTriangle, className: "bg-amber-50 text-amber-950" },
  completed: { label: "Completed", icon: Check, className: "bg-slate-100 text-navy" },
  cancelled: { label: "Cancelled", icon: X, className: "bg-slate-100 text-slate-700" },
  open: { label: "Open", icon: CircleHelp, className: "bg-lavender text-lavender-ink" },
  accepted: { label: "Accepted", icon: Check, className: "bg-teal-mist text-teal-deep" },
  resolved: { label: "Resolved", icon: Check, className: "bg-slate-100 text-navy" },
  pending: { label: "Pending verification", icon: ShieldQuestion, className: "bg-amber-50 text-amber-950" },
  rejected: { label: "Rejected", icon: X, className: "bg-slate-100 text-slate-700" },
  sample: { label: "Sample data", icon: ShieldQuestion, className: "bg-lavender text-lavender-ink" },
};

export default function StatusBadge({ status, label }) {
  const item = MAP[status] || { label: humanize(status), icon: CircleHelp, className: "bg-slate-100 text-navy" };
  const Icon = item.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 font-semibold ${item.className}`}>
      <Icon size={16} aria-hidden="true" />
      {label || item.label}
    </span>
  );
}
