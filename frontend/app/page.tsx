"use client";

import { useRouter } from "next/navigation";
import { GiftFinderForm } from "@/components/GiftFinderForm";
import { useAuth } from "@/lib/auth";
import type { RecommendationRequest } from "@/lib/types";

export default function HomePage() {
  const router = useRouter();
  const { user } = useAuth();

  function handleSubmit(body: Partial<RecommendationRequest>) {
    sessionStorage.setItem("giftwell_request", JSON.stringify(body));
    router.push("/results");
  }

  return (
    <div className="grid items-center gap-10 py-6 lg:grid-cols-2 lg:gap-16 lg:py-12">
      <section className="order-2 lg:order-1">
        <span className="inline-flex items-center gap-2 rounded-full bg-brand-light px-3 py-1 text-xs font-semibold text-brand">
          <span className="h-1.5 w-1.5 rounded-full bg-brand" /> AI-curated gifting
        </span>
        <h1 className="mt-4 text-4xl font-extrabold leading-[1.1] tracking-tight sm:text-5xl">
          Show up for the people you{" "}
          <span className="text-brand">love.</span>
        </h1>
        <p className="mt-4 max-w-md text-lg text-ink-muted">
          Tell us about them and the occasion. We&apos;ll curate a handful of
          thoughtful, personal gift ideas — each with a reason it fits, streamed
          to you as we find them.
        </p>
        <ul className="mt-6 space-y-2.5 text-sm text-ink-muted">
          {[
            "Grounded in a real, curated catalog",
            "Personalized to their interests and your budget",
            "Optional live web search for fresh ideas",
          ].map((t) => (
            <li key={t} className="flex items-center gap-2.5">
              <span className="grid h-5 w-5 place-items-center rounded-full bg-brand-light text-brand">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                  <path d="M5 13l4 4L19 7" />
                </svg>
              </span>
              {t}
            </li>
          ))}
        </ul>
        {!user && (
          <p className="mt-6 text-sm text-ink-muted">
            No account needed.{" "}
            <a href="/signup" className="font-semibold text-brand">
              Sign up
            </a>{" "}
            to save gifts and revisit past searches.
          </p>
        )}
      </section>

      <section className="order-1 lg:order-2">
        <GiftFinderForm onSubmit={handleSubmit} />
      </section>
    </div>
  );
}
