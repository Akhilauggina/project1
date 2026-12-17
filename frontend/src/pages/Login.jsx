import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/Logo";
import useTitle from "../hooks/useTitle";
import { useAuth } from "../context/AuthContext";
import { homeFor } from "../utils";

const DEMOS = [
  ["Maya Chen", "maya@accessflow.dev", "User"],
  ["Samuel Okonkwo", "samuel@accessflow.dev", "Staff"],
  ["Priya Nair", "priya@accessflow.dev", "Admin"],
];

export default function Login() {
  useTitle("Sign in");
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event, nextEmail = email, nextPassword = password) => {
    event?.preventDefault();
    const next = {};
    if (!nextEmail.includes("@")) next.email = "Enter the email address for the account.";
    if (!nextPassword) next.password = "Enter the password.";
    setErrors(next);
    if (Object.keys(next).length) return;
    setBusy(true);
    setFormError("");
    try {
      const user = await login(nextEmail, nextPassword);
      navigate(homeFor(user.role));
    } catch (err) {
      setFormError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main id="main" className="grid min-h-screen lg:grid-cols-2">
      <section className="hidden bg-navy p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <Logo to="/" light />
        <div>
          <h1 className="font-display text-5xl">Sign in and continue the visit.</h1>
          <p className="mt-4 max-w-md text-lg text-slate-200">Demo accounts are local sample users. They are not production credentials.</p>
        </div>
        <p className="text-teal">Every service. One accessible journey.</p>
      </section>
      <section className="flex items-center px-4 py-10">
        <form className="mx-auto w-full max-w-md space-y-4" onSubmit={submit} noValidate>
          <div className="lg:hidden"><Logo /></div>
          <h1 className="font-display text-4xl text-navy">Sign in</h1>
          {formError && <p role="alert" className="rounded-2xl bg-rose-50 p-3 text-rose-900">{formError}</p>}
          <div>
            <label className="mb-1 block font-semibold" htmlFor="email">Email</label>
            <input id="email" className={`field ${errors.email ? "field-error" : ""}`} type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} aria-invalid={Boolean(errors.email)} aria-describedby={errors.email ? "email-error" : undefined} />
            {errors.email && <p id="email-error" className="mt-1 font-semibold text-rose-800">{errors.email}</p>}
          </div>
          <div>
            <label className="mb-1 block font-semibold" htmlFor="password">Password</label>
            <input id="password" className={`field ${errors.password ? "field-error" : ""}`} type="password" autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} aria-invalid={Boolean(errors.password)} aria-describedby={errors.password ? "password-error" : undefined} />
            {errors.password && <p id="password-error" className="mt-1 font-semibold text-rose-800">{errors.password}</p>}
          </div>
          <button className="btn btn-primary w-full" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          <p>New here? <Link className="font-semibold text-teal-ink underline" to="/register">Create a user account</Link></p>
          <div className="rounded-3xl bg-lavender p-4">
            <p className="font-semibold text-lavender-ink">Local demo accounts</p>
            <p className="mt-1 text-lavender-ink">Password for each: AccessFlow123!</p>
            <div className="mt-3 flex flex-col gap-2">
              {DEMOS.map(([name, demoEmail, role]) => (
                <button key={demoEmail} type="button" className="btn btn-ghost justify-between" onClick={(event) => { setEmail(demoEmail); setPassword("AccessFlow123!"); submit(event, demoEmail, "AccessFlow123!"); }}>
                  <span>{name}</span><span>{role}</span>
                </button>
              ))}
            </div>
          </div>
        </form>
      </section>
    </main>
  );
}
