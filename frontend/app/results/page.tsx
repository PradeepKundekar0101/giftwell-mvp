"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ProductCard } from "@/components/ProductCard";
import { ProgressSteps, type Step, type StepStatus } from "@/components/ProgressSteps";
import { streamRecommend } from "@/lib/api";
import type { RecommendationItem, RecommendationRequest } from "@/lib/types";

type Phase = "streaming" | "done" | "error";

const STAGE_LABEL: Record<string, string> = {
  profile: "Reading the recipient profile",
  catalog: "Searching the curated catalog",
  web: "Searching the web for fresh ideas",
  curating: "Curating the best matches",
};

export default function ResultsPage() {
  const router = useRouter();
  const [request, setRequest] = useState<Partial<RecommendationRequest> | null>(null);
  const [steps, setSteps] = useState<Step[]>([]);
  const [status, setStatus] = useState<Record<string, StepStatus>>({});
  const [items, setItems] = useState<RecommendationItem[]>([]);
  const [phase, setPhase] = useState<Phase>("streaming");
  const [error, setError] = useState<string | null>(null);
  const [degraded, setDegraded] = useState(false);

  useEffect(() => {
    const raw = sessionStorage.getItem("giftwell_request");
    if (!raw) {
      router.replace("/");
      return;
    }
    const body = JSON.parse(raw) as Partial<RecommendationRequest>;
    setRequest(body);

    const order = ["profile", "catalog", ...(body.sources?.includes("web") ? ["web"] : []), "curating"];
    const stepDefs = order.map((k) => ({ key: k, label: STAGE_LABEL[k] }));
    setSteps(stepDefs);
    setStatus(Object.fromEntries(order.map((k) => [k, "pending" as StepStatus])));

    const controller = new AbortController();

    const advance = (stage: string) => {
      setStatus(() => {
        const next: Record<string, StepStatus> = {};
        let reached = false;
        for (const { key } of stepDefs) {
          if (key === stage) {
            next[key] = "active";
            reached = true;
          } else {
            next[key] = reached ? "pending" : "done";
          }
        }
        return next;
      });
    };

    streamRecommend(
      body,
      {
        onStage: (stage) => advance(stage),
        onItem: (item) => setItems((prev) => [...prev, item]),
        onDone: (info) => {
          setDegraded(info.degraded);
          setStatus((prev) =>
            Object.fromEntries(Object.keys(prev).map((k) => [k, "done" as StepStatus])),
          );
          setPhase("done");
        },
        onError: (message) => {
          setError(message);
          setPhase("error");
        },
      },
      controller.signal,
    ).catch((e) => {
      if (e?.name !== "AbortError") {
        setError("Connection lost. Please try again.");
        setPhase("error");
      }
    });

    return () => controller.abort();
  }, [router]);

  const summary = request
    ? `${request.occasion} gift for your ${request.relationship_type}`
    : "Your gifts";

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold capitalize tracking-tight">{summary}</h1>
          {request?.recipient_details && (
            <p className="mt-1 max-w-2xl text-ink-muted">{request.recipient_details}</p>
          )}
        </div>
        <Link href="/" className="btn-ghost">
          ← New search
        </Link>
      </div>

      <div className="grid gap-8 lg:grid-cols-[260px_1fr]">
        {/* Progress rail */}
        <aside className="lg:sticky lg:top-24 lg:self-start">
          <div className="card p-5">
            <p className="mb-4 text-xs font-bold uppercase tracking-wide text-ink-muted">
              {phase === "done" ? "Done" : "Curating…"}
            </p>
            <ProgressSteps steps={steps} status={status} />
            {phase === "streaming" && (
              <p className="mt-4 text-xs text-ink-muted">
                Gifts appear below as soon as they&apos;re ready.
              </p>
            )}
          </div>
        </aside>

        {/* Results */}
        <section>
          {degraded && (
            <div className="mb-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-800">
              Our AI curator was briefly unavailable, so these are budget-matched
              picks without personalized notes.
            </div>
          )}

          {phase === "error" ? (
            <div className="card p-8 text-center">
              <p className="text-ink-muted">{error}</p>
              <Link href="/" className="btn-primary mt-4">
                Try again
              </Link>
            </div>
          ) : (
            <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
              {items.map((item) => (
                <div key={`${item.rank}-${item.product.id}`} className="animate-fade-up">
                  <ProductCard
                    product={item.product}
                    rank={item.rank}
                    reason={item.reason}
                  />
                </div>
              ))}

              {/* Skeletons while streaming and fewer than expected have arrived */}
              {phase === "streaming" &&
                Array.from({ length: Math.max(0, 3 - items.length) }).map((_, i) => (
                  <div key={`skeleton-${i}`} className="card overflow-hidden" aria-hidden>
                    <div className="aspect-[4/3] w-full animate-pulse bg-brand-soft" />
                    <div className="space-y-2.5 p-4">
                      <div className="h-4 w-3/4 animate-pulse rounded bg-brand-soft" />
                      <div className="h-3 w-full animate-pulse rounded bg-brand-soft" />
                      <div className="h-3 w-5/6 animate-pulse rounded bg-brand-soft" />
                    </div>
                  </div>
                ))}
            </div>
          )}

          {phase === "done" && items.length === 0 && (
            <div className="card p-8 text-center text-ink-muted">
              We couldn&apos;t find a good match. Try widening the budget or vibe.
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
