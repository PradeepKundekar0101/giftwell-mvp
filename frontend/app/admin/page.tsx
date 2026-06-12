"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, formatPrice } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Product } from "@/lib/types";

const EMPTY = {
  name: "",
  description: "",
  price_dollars: "",
  category: "",
  product_url: "",
  image_url: "",
  occasion_tags: "",
  recipient_tags: "",
  vibe_tags: "",
};

export default function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [form, setForm] = useState({ ...EMPTY });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    const res = await api.listProducts({ limit: 100 });
    setProducts(res.items);
  }

  useEffect(() => {
    if (user?.is_admin) void load();
  }, [user]);

  if (authLoading) return <p className="text-ink/50">Loading…</p>;
  if (!user || !user.is_admin) {
    return (
      <div className="card p-8 text-center text-ink/60">
        Admin access required.{" "}
        <Link href="/login" className="text-brand underline">
          Log in
        </Link>{" "}
        with an admin account.
      </div>
    );
  }

  function tags(value: string): string[] {
    return value
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
  }

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.createProduct({
        name: form.name,
        description: form.description,
        price_cents: form.price_dollars
          ? Math.round(Number(form.price_dollars) * 100)
          : null,
        category: form.category,
        product_url: form.product_url || null,
        image_url: form.image_url || null,
        occasion_tags: tags(form.occasion_tags),
        recipient_tags: tags(form.recipient_tags),
        vibe_tags: tags(form.vibe_tags),
      });
      setForm({ ...EMPTY });
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create product");
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: string) {
    await api.deleteProduct(id);
    await load();
  }

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-semibold">Catalog admin</h1>

      <form onSubmit={create} className="card space-y-4 p-6">
        <h2 className="font-medium">Add a product</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <input
            required
            placeholder="Name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="field"
          />
          <input
            placeholder="Price (USD, e.g. 45)"
            value={form.price_dollars}
            onChange={(e) => setForm({ ...form, price_dollars: e.target.value })}
            className="field"
          />
          <input
            placeholder="Category"
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
            className="field"
          />
          <input
            placeholder="Product URL"
            value={form.product_url}
            onChange={(e) => setForm({ ...form, product_url: e.target.value })}
            className="field"
          />
          <input
            placeholder="Image URL"
            value={form.image_url}
            onChange={(e) => setForm({ ...form, image_url: e.target.value })}
            className="field"
          />
          <input
            placeholder="Occasion tags (comma-separated)"
            value={form.occasion_tags}
            onChange={(e) => setForm({ ...form, occasion_tags: e.target.value })}
            className="field"
          />
          <input
            placeholder="Recipient tags (comma-separated)"
            value={form.recipient_tags}
            onChange={(e) => setForm({ ...form, recipient_tags: e.target.value })}
            className="field"
          />
          <input
            placeholder="Vibe tags (comma-separated)"
            value={form.vibe_tags}
            onChange={(e) => setForm({ ...form, vibe_tags: e.target.value })}
            className="field"
          />
        </div>
        <textarea
          placeholder="Description"
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
          rows={2}
          className="field resize-none"
        />
        {error && <p className="text-sm text-brand-dark">{error}</p>}
        <button type="submit" disabled={busy} className="btn-primary">
          {busy ? "Saving…" : "Add product"}
        </button>
      </form>

      <div className="space-y-3">
        <h2 className="font-medium">Catalog ({products.length})</h2>
        <ul className="divide-y divide-ink/10 overflow-hidden rounded-2xl border border-ink/10 bg-white">
          {products.map((p) => (
            <li key={p.id} className="flex items-center gap-3 p-3">
              <div className="h-12 w-12 shrink-0 overflow-hidden rounded-lg bg-ink/5">
                {p.image_url && (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={p.image_url}
                    alt={p.name}
                    className="h-full w-full object-cover"
                  />
                )}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{p.name}</p>
                <p className="text-sm text-ink/50">
                  {formatPrice(p.price_cents, p.currency)} · {p.category || "—"} ·{" "}
                  {p.source}
                </p>
              </div>
              <button onClick={() => remove(p.id)} className="btn-ghost">
                Delete
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
