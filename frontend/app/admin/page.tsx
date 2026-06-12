"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ProductForm } from "@/components/admin/ProductForm";
import { api, formatPrice } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Product } from "@/lib/types";

type Editing = Product | "new" | null;

function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-ink/40 p-4 backdrop-blur-sm">
      <div className="my-8 w-full max-w-2xl rounded-2xl bg-white p-6 shadow-card">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-bold">{title}</h2>
          <button onClick={onClose} className="text-ink-muted hover:text-ink" aria-label="Close">✕</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export default function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const [products, setProducts] = useState<Product[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [query, setQuery] = useState("");
  const [editing, setEditing] = useState<Editing>(null);
  const [importing, setImporting] = useState(false);
  const [importText, setImportText] = useState("");
  const [importMsg, setImportMsg] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  async function load() {
    const res = await api.listProducts({ limit: 100 });
    setProducts(res.items);
    setLoaded(true);
  }

  useEffect(() => {
    if (user?.is_admin) void load();
  }, [user]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return products;
    return products.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.category.toLowerCase().includes(q),
    );
  }, [products, query]);

  function flash(msg: string) {
    setToast(msg);
    setTimeout(() => setToast(null), 2500);
  }

  async function handleSave(values: Partial<Product>) {
    if (editing && editing !== "new") {
      await api.updateProduct(editing.id, values);
      flash("Product updated");
    } else {
      await api.createProduct(values);
      flash("Product added");
    }
    setEditing(null);
    await load();
  }

  async function toggleStock(p: Product) {
    await api.updateProduct(p.id, { in_stock: !p.in_stock });
    await load();
  }

  async function remove(p: Product) {
    if (!confirm(`Delete “${p.name}”?`)) return;
    await api.deleteProduct(p.id);
    flash("Product deleted");
    await load();
  }

  async function runImport() {
    setImportMsg(null);
    let parsed: unknown;
    try {
      parsed = JSON.parse(importText);
    } catch {
      setImportMsg("Invalid JSON");
      return;
    }
    const list = Array.isArray(parsed) ? parsed : (parsed as { products?: unknown }).products;
    if (!Array.isArray(list)) {
      setImportMsg('Expected a JSON array of products, or { "products": [...] }');
      return;
    }
    try {
      const res = await api.importProducts(list as Partial<Product>[]);
      setImporting(false);
      setImportText("");
      flash(`Imported ${res.created} products`);
      await load();
    } catch (e) {
      setImportMsg(e instanceof Error ? e.message : "Import failed");
    }
  }

  if (authLoading) return <p className="text-ink-muted">Loading…</p>;
  if (!user || !user.is_admin) {
    return (
      <div className="card p-8 text-center text-ink-muted">
        Admin access required.{" "}
        <Link href="/login" className="font-semibold text-brand">Log in</Link>{" "}
        with an admin account.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight">Catalog admin</h1>
          <p className="text-sm text-ink-muted">{products.length} products</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setImporting(true)} className="btn-ghost">Bulk import</button>
          <button onClick={() => setEditing("new")} className="btn-primary">+ Add product</button>
        </div>
      </div>

      <input
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Search by name or category…"
        className="field max-w-md"
      />

      <div className="overflow-hidden rounded-2xl border border-ink/10 bg-white shadow-card">
        <table className="w-full text-sm">
          <thead className="border-b border-ink/10 bg-brand-soft/60 text-left text-xs uppercase tracking-wide text-ink-muted">
            <tr>
              <th className="px-4 py-3 font-semibold">Product</th>
              <th className="px-4 py-3 font-semibold">Price</th>
              <th className="px-4 py-3 font-semibold">Category</th>
              <th className="px-4 py-3 font-semibold">Stock</th>
              <th className="px-4 py-3 text-right font-semibold">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-ink/8">
            {filtered.map((p) => (
              <tr key={p.id} className="hover:bg-brand-soft/30">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-3">
                    <div className="h-11 w-11 shrink-0 overflow-hidden rounded-lg bg-brand-soft">
                      {p.image_url && (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={p.image_url} alt="" className="h-full w-full object-cover" />
                      )}
                    </div>
                    <div className="min-w-0">
                      <p className="truncate font-semibold">{p.name}</p>
                      <p className="truncate text-xs text-ink-muted">
                        {p.source === "web" ? "web" : "curated"}
                        {p.product_url ? " · linked" : " · no link"}
                      </p>
                    </div>
                  </div>
                </td>
                <td className="px-4 py-3 font-medium">{formatPrice(p.price_cents, p.currency)}</td>
                <td className="px-4 py-3 capitalize text-ink-muted">{p.category || "—"}</td>
                <td className="px-4 py-3">
                  <button
                    onClick={() => toggleStock(p)}
                    className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                      p.in_stock ? "bg-green-100 text-green-700" : "bg-ink/10 text-ink-muted"
                    }`}
                  >
                    {p.in_stock ? "In stock" : "Out"}
                  </button>
                </td>
                <td className="px-4 py-3">
                  <div className="flex justify-end gap-1.5">
                    <button onClick={() => setEditing(p)} className="rounded-lg px-2.5 py-1 text-xs font-semibold text-brand hover:bg-brand-light">Edit</button>
                    <button onClick={() => remove(p)} className="rounded-lg px-2.5 py-1 text-xs font-semibold text-red-600 hover:bg-red-50">Delete</button>
                  </div>
                </td>
              </tr>
            ))}
            {loaded && filtered.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-10 text-center text-ink-muted">
                  No products match.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {editing && (
        <Modal title={editing === "new" ? "Add product" : "Edit product"} onClose={() => setEditing(null)}>
          <ProductForm
            initial={editing === "new" ? null : editing}
            onSubmit={handleSave}
            onCancel={() => setEditing(null)}
          />
        </Modal>
      )}

      {importing && (
        <Modal title="Bulk import products" onClose={() => setImporting(false)}>
          <p className="mb-3 text-sm text-ink-muted">
            Paste a JSON array of products. Each needs at least a <code>name</code>;
            optional: <code>description, price_cents, category, product_url,
            image_url, occasion_tags, recipient_tags, vibe_tags</code>.
          </p>
          <textarea
            value={importText}
            onChange={(e) => setImportText(e.target.value)}
            rows={10}
            placeholder='[{"name":"Wireless Earbuds","price_cents":12900,"category":"tech","product_url":"https://…"}]'
            className="field font-mono text-xs"
          />
          {importMsg && <p className="mt-2 text-sm text-red-600">{importMsg}</p>}
          <div className="mt-4 flex justify-end gap-2">
            <button onClick={() => setImporting(false)} className="btn-ghost">Cancel</button>
            <button onClick={runImport} className="btn-primary">Import</button>
          </div>
        </Modal>
      )}

      {toast && (
        <div className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-xl bg-ink px-4 py-2.5 text-sm font-medium text-white shadow-lift">
          {toast}
        </div>
      )}
    </div>
  );
}
