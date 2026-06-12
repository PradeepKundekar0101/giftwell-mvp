"use client";

import { useState } from "react";
import { api, formatPrice } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Product } from "@/lib/types";

export function ProductCard({
  product,
  rank,
  reason,
  initiallySaved = false,
}: {
  product: Product;
  rank?: number;
  reason?: string;
  initiallySaved?: boolean;
}) {
  const { user } = useAuth();
  const [saved, setSaved] = useState(initiallySaved);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [imgError, setImgError] = useState(false);

  async function toggleSave() {
    if (!user) {
      setError("Log in to save");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      if (saved) {
        await api.unsave(product.id);
        setSaved(false);
      } else {
        await api.save(product.id);
        setSaved(true);
      }
    } catch {
      setError("Could not update");
    } finally {
      setBusy(false);
    }
  }

  const showImg = product.image_url && !imgError;

  return (
    <article className="card group flex flex-col overflow-hidden transition hover:-translate-y-0.5 hover:shadow-lift">
      <div className="relative aspect-[4/3] w-full overflow-hidden bg-brand-soft">
        {showImg ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={product.image_url as string}
            alt={product.name}
            loading="lazy"
            onError={() => setImgError(true)}
            className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.03]"
          />
        ) : (
          <div className="flex h-full items-center justify-center px-5 text-center text-sm font-medium text-brand/70">
            {product.name}
          </div>
        )}

        {rank !== undefined && (
          <span className="absolute left-3 top-3 grid h-7 w-7 place-items-center rounded-full bg-brand text-xs font-bold text-white shadow">
            {rank}
          </span>
        )}
        <span className="absolute right-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-semibold text-ink-muted shadow-sm">
          {product.source === "web" ? "From the web" : "Curated"}
        </span>

        <button
          onClick={toggleSave}
          disabled={busy}
          aria-label={saved ? "Unsave" : "Save"}
          className={`absolute bottom-3 right-3 grid h-9 w-9 place-items-center rounded-full shadow-sm transition ${
            saved
              ? "bg-brand text-white"
              : "bg-white/90 text-ink hover:text-brand"
          }`}
        >
          <svg width="17" height="17" viewBox="0 0 24 24" fill={saved ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2">
            <path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.6l-1-1a5.5 5.5 0 1 0-7.8 7.8l1 1L12 21l7.8-7.6 1-1a5.5 5.5 0 0 0 0-7.8Z" />
          </svg>
        </button>
      </div>

      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex items-start justify-between gap-2">
          <h3
            className="line-clamp-2 text-[15px] font-bold leading-snug"
            title={product.name}
          >
            {product.name}
          </h3>
          <span className="shrink-0 rounded-lg bg-brand-light px-2 py-0.5 text-sm font-bold text-brand">
            {formatPrice(product.price_cents, product.currency)}
          </span>
        </div>

        {reason && (
          <p className="line-clamp-4 text-sm leading-relaxed text-ink-muted">
            <span className="font-semibold text-ink">Why it fits — </span>
            {reason}
          </p>
        )}

        {product.product_url && (
          <a
            href={product.product_url}
            target="_blank"
            rel="noreferrer"
            className="mt-auto inline-flex items-center gap-1 pt-1 text-sm font-semibold text-brand hover:gap-2"
          >
            View gift
            <span aria-hidden>→</span>
          </a>
        )}
        {error && <p className="text-xs text-rose-600">{error}</p>}
      </div>
    </article>
  );
}
