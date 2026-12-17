import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/Logo";
import useTitle from "../hooks/useTitle";
import { useAuth } from "../context/AuthContext";

export default function Register() {
  useTitle("Create account");
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  const submit = async (event) => {
    event.preventDefault();
    const next = {};
    if (form.name.trim().length < 2) next.name = "Enter your name.";
    if (!form.email.includes("@")) next.email = "Enter a valid email address.";
    if (form.password.length < 8) next.password = "Use at least 8 characters.";
    if (form.password !== form.confirm) next.confirm = "Passwords do not match.";
    setErrors(next);
    if (Object.keys(next).length) return;
    setBusy(true);
    setFormError("");
    try {
      await register(form.name.trim(), form.email.trim(), form.password);
      navigate("/app/profile");
    } catch (err) {
      setFormError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const field = (id, label, type = "text") => (
    <div>
      <label className="mb-1 block font-semibold" htmlFor={id}>{label}</label>
      <input id={id} type={type} className={`field ${errors[id] ? "field-error" : ""}`} value={form[id === "name" ? "name" : id]} onChange={set(id === "name" ? "name" : id)} aria-invalid={Boolean(errors[id])} aria-describedby={errors[id] ? `${id}-error` : undefined} />
      {errors[id] && <p id={`${id}-error`} className="mt-1 font-semibold text-rose-800">{errors[id]}</p>}
    </div>
  );

  return (
    <main id="main" className="mx-auto flex min-h-screen max-w-lg flex-col justify-center px-4 py-10">
      <Logo />
      <h1 className="mt-6 font-display text-4xl text-navy">Create your account</h1>
      <p className="mt-2 text-slate-700">New accounts are users. Staff and administrator accounts are seeded for the demo.</p>
      <form className="mt-6 space-y-4" onSubmit={submit} noValidate>
        {formError && <p role="alert" className="rounded-2xl bg-rose-50 p-3 text-rose-900">{formError}</p>}
        {field("name", "Full name")}
        {field("email", "Email", "email")}
        {field("password", "Password", "password")}
        {field("confirm", "Confirm password", "password")}
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? "Creating account…" : "Create account"}</button>
      </form>
      <p className="mt-4">Already registered? <Link className="font-semibold text-teal-ink underline" to="/login">Sign in</Link></p>
    </main>
  );
}
