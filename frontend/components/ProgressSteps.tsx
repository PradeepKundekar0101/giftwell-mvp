"use client";

export type StepStatus = "pending" | "active" | "done";

export interface Step {
  key: string;
  label: string;
}

export function ProgressSteps({
  steps,
  status,
}: {
  steps: Step[];
  status: Record<string, StepStatus>;
}) {
  return (
    <ol className="flex flex-col gap-3">
      {steps.map((step) => {
        const s = status[step.key] ?? "pending";
        return (
          <li key={step.key} className="flex items-center gap-3">
            <span
              className={`grid h-7 w-7 shrink-0 place-items-center rounded-full border text-xs ${
                s === "done"
                  ? "border-brand bg-brand text-white"
                  : s === "active"
                    ? "border-brand text-brand"
                    : "border-ink/15 text-ink-muted/50"
              }`}
            >
              {s === "done" ? (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                  <path d="M5 13l4 4L19 7" />
                </svg>
              ) : s === "active" ? (
                <span className="h-3 w-3 animate-spin rounded-full border-2 border-brand border-t-transparent" />
              ) : (
                <span className="h-1.5 w-1.5 rounded-full bg-current" />
              )}
            </span>
            <span
              className={`text-sm font-medium ${
                s === "pending" ? "text-ink-muted/60" : "text-ink"
              }`}
            >
              {step.label}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
