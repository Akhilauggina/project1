export function humanize(value) {
  return String(value || "").replaceAll("_", " ");
}

export function greeting(date = new Date()) {
  const hour = date.getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

export function formatWhen(value) {
  if (!value) return "";
  const raw = String(value);
  const utc = /[zZ]$|[+-]\d{2}:\d{2}$/.test(raw) ? raw : `${raw}Z`;
  const date = new Date(utc);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export function homeFor(role) {
  if (role === "staff") return "/staff";
  if (role === "admin") return "/admin";
  return "/app";
}

export function validationCopy(status) {
  if (status === "verified_accessible") return "Verified in the sample records. Every connection on this route is marked step-free, available, and verified.";
  if (status === "verified_with_unknowns") return "Some facilities on this route have unknown or unverified status. Unknown is not the same as accessible.";
  if (status === "no_route") return "No route satisfies the mandatory access requirements with the current facility status.";
  if (status === "no_verified_route") return "No verified route meets these access requirements.";
  return humanize(status);
}
