"use client";

import { useState } from "react";
import type { Product } from "@/lib/types";

const joinTags = (t: string[] | undefined) => (t ?? []).join(", ");
const splitTags = (v: string) =>
  v.split(",").map((x) => x.trim()).filter(Boolean);

export interface ProductFormProps {
  initial?: Product | null;
  onSubmit: (values: Partial<Product>) => Promise<void>;
  onCancel: () => void;
}

export function ProductForm({ initial, onSubmit, onCancel }: ProductFormProps) {
  const [name, setName] = useState(initial?.name ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const [price, setPrice] = useState(
    initial?.price_cents != null ? String(initial.price_cents / 100) : "",
  );
  const [category, setCategory] = useState(initial?.category ?? "");
  const [productUrl, setProductUrl] = useState(initial?.product_url ?? "");
  const [imageUrl, setImageUrl] = useState(initial?.image_url ?? "");
  const [occasion, setOccasion] = useState(joinTags(initial?.occasion_tags));
  const [recipient, setRecipient] = useState(joinTags(initial?.recipient_tags));
  const [vibe, setVibe] = useState(joinTags(initial?.vibe_tags));
  const [inStock, setInStock] = useState(initial?.in_stock ?? true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onSubmit({
        name: name.trim(),
        description: description.trim(),
        price_cents: price ? Math.round(Number(price) * 100) : null,
        category: category.trim(),
        product_url: productUrl.trim() || null,
        image_url: imageUrl.trim() || null,
        occasion_tags: splitTags(occasion),
        recipient_tags: splitTags(recipient),
        vibe_tags: splitTags(vibe),
        in_stock: inStock,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="sm:col-span-2">
          <span className="label">Name</span>
          <input required value={name} onChange={(e) => setName(e.target.value)} className="field" />
        </label>
        <label>
          <span className="label">Price (USD)</span>
          <input value={price} onChange={(e) => setPrice(e.target.value)} placeholder="45" inputMode="decimal" className="field" />
        </label>
        <label>
          <span className="label">Category</span>
          <input value={category} onChange={(e) => setCategory(e.target.value)} placeholder="kitchen" className="field" />
        </label>
        <label className="sm:col-span-2">
          <span className="label">Description</span>
          <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={2} className="field resize-none" />
        </label>
        <label className="sm:col-span-2">
          <span className="label">Product URL (where to buy)</span>
          <input value={productUrl} onChange={(e) => setProductUrl(e.target.value)} placeholder="https://…" className="field" />
        </label>
        <label className="sm:col-span-2">
          <span className="label">Image URL</span>
          <div className="flex gap-3">
            <input value={imageUrl} onChange={(e) => setImageUrl(e.target.value)} placeholder="https://…" className="field" />
            {imageUrl && (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={imageUrl} alt="" className="h-11 w-11 shrink-0 rounded-lg object-cover" />
            )}
          </div>
        </label>
        <label>
          <span className="label">Occasion tags</span>
          <input value={occasion} onChange={(e) => setOccasion(e.target.value)} placeholder="birthday, christmas" className="field" />
        </label>
        <label>
          <span className="label">Recipient tags</span>
          <input value={recipient} onChange={(e) => setRecipient(e.target.value)} placeholder="mom, friend" className="field" />
        </label>
        <label>
          <span className="label">Vibe tags</span>
          <input value={vibe} onChange={(e) => setVibe(e.target.value)} placeholder="cozy, foodie" className="field" />
        </label>
        <label className="flex items-center gap-2.5 self-end pb-2.5">
          <input type="checkbox" checked={inStock} onChange={(e) => setInStock(e.target.checked)} className="h-4 w-4 accent-brand" />
          <span className="text-sm font-medium">In stock</span>
        </label>
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      <div className="flex justify-end gap-2 pt-2">
        <button type="button" onClick={onCancel} className="btn-ghost">Cancel</button>
        <button type="submit" disabled={busy} className="btn-primary">
          {busy ? "Saving…" : initial ? "Save changes" : "Add product"}
        </button>
      </div>
    </form>
  );
}
