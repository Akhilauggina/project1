import { Link } from "react-router-dom";
import useTitle from "../hooks/useTitle";

export default function NotFound() {
  useTitle("Page not found");
  return (
    <main id="main" className="mx-auto flex min-h-screen max-w-xl flex-col justify-center px-6">
      <p className="eyebrow">404</p>
      <h1 className="mt-2 font-display text-5xl text-navy">That page is not on the route</h1>
      <p className="mt-4 text-lg">The address does not match a page in AccessFlow.</p>
      <Link className="btn btn-primary mt-6 w-fit" to="/">Back to the start</Link>
    </main>
  );
}
