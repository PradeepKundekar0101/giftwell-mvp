"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ProductCard } from "@/components/ProductCard";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { SavedProduct } from "@/lib/types";

export default function SavedPage() {
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<SavedProduct[] | null>(null);

  useEffect(() => {
    if (!user) return;
    void api.listSaved().then(setItems).catch(() => setItems([]));
  }, [user]);

  if (authLoading) return <p className="text-ink/50">Loading…</p>;

  if (!user) {
    return (
      <div className="card p-8 text-center">
        <p className="text-ink/60">
          Please{" "}
          <Link href="/login" className="text-brand underline">
            log in
          </Link>{" "}
          to see your saved gifts.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Saved gifts</h1>
      {items === null ? (
        <p className="text-ink/50">Loading…</p>
      ) : items.length === 0 ? (
        <div className="card p-8 text-center text-ink/50">
          Nothing saved yet. Find some gifts and tap ♡ to keep them here.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((s) => (
            <ProductCard key={s.id} product={s.product} initiallySaved />
          ))}
        </div>
      )}
    </div>
  );
}
