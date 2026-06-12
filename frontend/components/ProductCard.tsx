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
      setError("Log in to save gifts");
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

  return (
    <div className="card flex flex-col overflow-hidden">
      <div className="relative aspect-[3/2] w-full bg-ink/5">
        {product.image_url && !imgError ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={product.image_url}
            alt={product.name}
            loading="lazy"
            onError={() => setImgError(true)}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full items-center justify-center px-4 text-center text-sm text-ink/40">
            {product.name}
          </div>
        )}
        {rank !== undefined && (
          <span className="absolute left-3 top-3 rounded-full bg-rose px-2.5 py-1 text-xs font-semibold text-white">
            #{rank}
          </span>
        )}
        <span className="absolute right-3 top-3 rounded-full bg-white/90 px-2 py-1 text-[11px] font-medium text-ink/70">
          {product.source === "web" ? "From the web" : "Catalog"}
        </span>
      </div>

      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex items-start justify-between gap-2">
          <h3 className="font-semibold leading-snug">{product.name}</h3>
          <span className="shrink-0 text-sm font-medium text-sage">
            {formatPrice(product.price_cents, product.currency)}
          </span>
        </div>

        {reason && (
          <p className="rounded-lg bg-rose/5 p-2.5 text-sm italic text-ink/80">
            “{reason}”
          </p>
        )}

        {product.description && (
          <p className="line-clamp-3 text-sm text-ink/60">
            {product.description}
          </p>
        )}

        <div className="mt-auto flex items-center gap-2 pt-2">
          <button
            onClick={toggleSave}
            disabled={busy}
            className={saved ? "btn-primary" : "btn-ghost"}
          >
            {saved ? "♥ Saved" : "♡ Save"}
          </button>
          {product.product_url && (
            <a
              href={product.product_url}
              target="_blank"
              rel="noreferrer"
              className="btn-ghost"
            >
              View →
            </a>
          )}
        </div>
        {error && <p className="text-xs text-rose-dark">{error}</p>}
      </div>
    </div>
  );
}
