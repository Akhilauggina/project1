import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import LoadingSkeleton from "../../components/LoadingSkeleton";
import SampleBanner from "../../components/SampleBanner";
import ServiceCard from "../../components/ServiceCard";
import StatusBadge from "../../components/StatusBadge";
import useTitle from "../../hooks/useTitle";
import { api } from "../../services/api";

export default function InstitutionDetail() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useTitle(data?.name || "Institution");

  useEffect(() => {
    api(`/api/institutions/${id}`).then(setData).catch((err) => setError(err.message));
  }, [id]);

  if (error) return <p role="alert" className="rounded-2xl bg-rose-50 p-4">{error}</p>;
  if (!data) return <LoadingSkeleton lines={6} />;

  return (
    <div className="space-y-6">
      <SampleBanner text={data.disclaimer} />
      <header>
        <p className="eyebrow capitalize">{data.kind}</p>
        <h1 className="font-display text-5xl text-navy">{data.name}</h1>
        <p className="mt-3 max-w-3xl text-lg">{data.summary}</p>
        <p className="mt-2">{data.address}, {data.city} · {data.phone} · {data.hours}</p>
        <p className="mt-3 max-w-3xl">This page does not give the building an overall accessibility rating. {data.verified_step_free_connections} step-free connections are verified in the sample records. {data.unknown_facilities} facilities are unknown and are not marked accessible. {data.unverified_connections} connections are unverified.</p>
        <Link className="btn btn-accent mt-5" to={`/app/plan?institution=${data.id}`}>Plan a journey here</Link>
      </header>
      <section>
        <h2 className="mb-4 font-display text-3xl text-navy">Services</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {data.services.map((service) => <ServiceCard key={service.id} service={service} />)}
        </div>
      </section>
      <section>
        <h2 className="mb-4 font-display text-3xl text-navy">Recorded features</h2>
        <div className="grid gap-4 md:grid-cols-2">
          {data.features.map((feature) => (
            <article key={feature.id} className="card p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xl font-semibold">{feature.name}</h3>
                <StatusBadge status={feature.status} />
              </div>
              <p className="mt-2">{feature.description}</p>
              <p className="mt-2 text-slate-700">{feature.location_name} · <StatusBadge status={feature.verification_status} /></p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
