"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { SearchSummary } from "@/lib/types";

export default function HistoryPage() {
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<SearchSummary[] | null>(null);

  useEffect(() => {
    if (!user) return;
    void api.listSearches().then(setItems).catch(() => setItems([]));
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
          to see your search history.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Search history</h1>
      {items === null ? (
        <p className="text-ink/50">Loading…</p>
      ) : items.length === 0 ? (
        <div className="card p-8 text-center text-ink/50">
          No searches yet.
        </div>
      ) : (
        <ul className="space-y-3">
          {items.map((s) => (
            <li key={s.id}>
              <Link
                href={`/history/${s.id}`}
                className="card flex items-center justify-between p-4 transition hover:border-brand"
              >
                <div>
                  <p className="font-medium capitalize">
                    {s.input.occasion} gift for {s.input.relationship_type}
                  </p>
                  <p className="line-clamp-1 text-sm text-ink/50">
                    {s.input.recipient_details}
                  </p>
                </div>
                <span className="text-sm text-ink/40">
                  {new Date(s.created_at).toLocaleDateString()}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
