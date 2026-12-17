import { Link } from "react-router-dom";

export default function Logo({ to = "/", light = false }) {
  return (
    <Link to={to} className={`inline-flex items-center gap-2 font-display text-2xl ${light ? "text-white" : "text-navy"}`}>
      <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
        <rect width="32" height="32" rx="10" fill={light ? "#E9E5FF" : "#111827"} />
        <path d="M6 23c5-9 7-9 11-9s6 1 9-8" fill="none" stroke={light ? "#115E59" : "#13B8A6"} strokeWidth="2.4" strokeLinecap="round" />
        <circle cx="25" cy="7" r="2" fill={light ? "#111827" : "#E9E5FF"} />
      </svg>
      AccessFlow
    </Link>
  );
}
