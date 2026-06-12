"use client";

import { useState } from "react";
import { GiftFinderForm } from "@/components/GiftFinderForm";
import { ProductCard } from "@/components/ProductCard";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { RecommendationRequest, RecommendationResponse } from "@/lib/types";

export default function HomePage() {
  const { user } = useAuth();
  const [result, setResult] = useState<RecommendationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(body: Partial<RecommendationRequest>) {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.recommend(body);
      setResult(res);
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Something went wrong. Please try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-10">
      <section className="text-center">
        <h1 className="mx-auto max-w-2xl text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">
          Show up for the people you love.
        </h1>
        <p className="mx-auto mt-4 max-w-xl text-ink/60">
          Tell us about them and the occasion. We&apos;ll curate a handful of
          thoughtful, personal gift ideas — each with a reason it fits.
        </p>
      </section>

      <div className="grid gap-8 lg:grid-cols-[1fr_1.2fr]">
        <div className="lg:sticky lg:top-8 lg:self-start">
          <GiftFinderForm onSubmit={handleSubmit} loading={loading} />
          {!user && (
            <p className="mt-3 text-center text-xs text-ink/50">
              You can use GiftWell without an account.{" "}
              <a href="/signup" className="text-rose underline">
                Sign up
              </a>{" "}
              to save gifts and revisit past searches.
            </p>
          )}
        </div>

        <div>
          {error && (
            <div className="card border-rose/30 bg-rose/5 p-4 text-sm text-rose-dark">
              {error}
            </div>
          )}

          {loading && (
            <div className="grid gap-4 sm:grid-cols-2">
              {Array.from({ length: 4 }).map((_, i) => (
                <div
                  key={i}
                  className="card h-72 animate-pulse bg-ink/5"
                  aria-hidden
                />
              ))}
            </div>
          )}

          {result && !loading && (
            <div className="space-y-4">
              {result.degraded && (
                <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
                  Our AI curator was unavailable, so these are budget-matched
                  picks without personalized notes.
                </p>
              )}
              <div className="grid gap-4 sm:grid-cols-2">
                {result.recommendations.map((item) => (
                  <ProductCard
                    key={item.product.id}
                    product={item.product}
                    rank={item.rank}
                    reason={item.reason}
                  />
                ))}
              </div>
            </div>
          )}

          {!result && !loading && !error && (
            <div className="card flex h-full min-h-[300px] flex-col items-center justify-center p-8 text-center text-ink/40">
              <p className="text-lg">Your curated gifts will appear here.</p>
              <p className="mt-1 text-sm">Fill in the form to get started.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
