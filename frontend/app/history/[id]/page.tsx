"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ProductCard } from "@/components/ProductCard";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { SearchDetail } from "@/lib/types";

export default function HistoryDetailPage() {
  const params = useParams<{ id: string }>();
  const { user, loading: authLoading } = useAuth();
  const [search, setSearch] = useState<SearchDetail | null>(null);
  const [missing, setMissing] = useState(false);

  useEffect(() => {
    if (!user || !params.id) return;
    void api
      .getSearch(params.id)
      .then(setSearch)
      .catch(() => setMissing(true));
  }, [user, params.id]);

  if (authLoading) return <p className="text-ink/50">Loading…</p>;
  if (!user)
    return (
      <p className="text-ink/60">
        Please{" "}
        <Link href="/login" className="text-brand underline">
          log in
        </Link>
        .
      </p>
    );
  if (missing) return <p className="text-ink/60">Search not found.</p>;
  if (!search) return <p className="text-ink/50">Loading…</p>;

  return (
    <div className="space-y-6">
      <Link href="/history" className="text-sm text-brand underline">
        ← Back to history
      </Link>
      <div>
        <h1 className="text-2xl font-semibold capitalize">
          {search.input.occasion} gift for {search.input.relationship_type}
        </h1>
        <p className="mt-1 text-ink/60">{search.input.recipient_details}</p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {search.recommendations.map((item) => (
          <ProductCard
            key={item.product.id}
            product={item.product}
            rank={item.rank}
            reason={item.reason}
          />
        ))}
      </div>
    </div>
  );
}
