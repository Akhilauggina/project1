import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { homeFor } from "../utils";
import LoadingSkeleton from "./LoadingSkeleton";

export default function Protected({ roles, children }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8"><LoadingSkeleton lines={4} /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) {
    return (
      <main id="main" className="mx-auto max-w-xl p-8">
        <h1 className="font-display text-4xl text-navy">That page is not available for this account</h1>
        <p className="mt-3 text-lg">Your role is {user.role}. Use the area assigned to that role.</p>
        <a className="btn btn-primary mt-6" href={homeFor(user.role)}>Go to your workspace</a>
      </main>
    );
  }
  return children;
}
