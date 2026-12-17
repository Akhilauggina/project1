import { Check, Footprints, MoveUpRight, PersonStanding } from "lucide-react";
import StatusBadge from "./StatusBadge";

function ModeIcon({ step }) {
  const Icon = !step ? Footprints : step.has_stairs ? PersonStanding : step.has_ramp || step.elevator_dependent ? MoveUpRight : step.status === "completed" ? Check : Footprints;
  return <Icon size={18} aria-hidden="true" />;
}

export default function JourneyTimeline({ steps = [], currentId }) {
  if (!steps.length) return <p>No steps have been generated.</p>;
  return (
    <ol className="relative space-y-0">
      {steps.map((step, index) => {
        const current = step.status === "current" || step.id === currentId;
        return (
          <li key={step.id || `${step.sequence}-${index}`} className="relative grid grid-cols-[auto_1fr] gap-4 pb-6" aria-current={current ? "step" : undefined}>
            {index < steps.length - 1 && <span className="absolute left-5 top-10 h-[calc(100%-1.5rem)] w-1 rounded-full bg-slate-200" aria-hidden="true" />}
            <span className={`relative z-10 flex h-10 w-10 items-center justify-center rounded-full ${current ? "bg-navy text-white" : step.status === "completed" ? "bg-teal-deep text-white" : "bg-lavender text-navy"}`}>
              <ModeIcon step={step} />
            </span>
            <div className={`rounded-3xl p-4 ${current ? "bg-white shadow-card" : "bg-white/70"}`}>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="font-semibold text-navy">{step.title}</h3>
                {step.status && <StatusBadge status={step.status} label={step.status === "pending" ? "Upcoming" : undefined} />}
                {step.has_stairs && <StatusBadge status="restricted" label="Includes stairs" />}
                {step.elevator_dependent && <StatusBadge status="unknown" label="Uses elevator" />}
                {step.has_ramp && <StatusBadge status="available" label="Ramp" />}
              </div>
              <p className="mt-2 text-lg">{step.instruction}</p>
              {step.facility_note && <p className="mt-2 font-semibold text-slate-800">{step.facility_note}</p>}
              <p className="mt-2 text-slate-600">{step.floor_name}{step.distance_m ? ` · about ${step.distance_m} m` : ""}</p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
