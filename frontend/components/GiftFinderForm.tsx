"use client";

import { useState } from "react";
import type { RecommendationRequest } from "@/lib/types";

const OCCASIONS = [
  "birthday", "christmas", "anniversary", "wedding", "housewarming",
  "graduation", "thank you", "mothers day", "fathers day", "get well",
];

const RELATIONSHIPS = [
  "friend", "partner", "mom", "dad", "sibling", "colleague",
  "grandparent", "kid", "teen",
];

const VIBES = [
  "cozy", "minimalist", "luxurious", "playful", "outdoorsy", "techie",
  "artistic", "wholesome", "adventurous", "relaxing", "foodie", "sporty",
  "sentimental",
];

export function GiftFinderForm({
  onSubmit,
  submitLabel = "Find gifts",
}: {
  onSubmit: (body: Partial<RecommendationRequest>) => void;
  submitLabel?: string;
}) {
  const [recipientDetails, setRecipientDetails] = useState("");
  const [occasion, setOccasion] = useState("birthday");
  const [relationship, setRelationship] = useState("friend");
  const [budgetMin, setBudgetMin] = useState(20);
  const [budgetMax, setBudgetMax] = useState(80);
  const [vibes, setVibes] = useState<string[]>([]);
  const [includeWeb, setIncludeWeb] = useState(false);

  function toggleVibe(v: string) {
    setVibes((prev) =>
      prev.includes(v) ? prev.filter((x) => x !== v) : [...prev, v],
    );
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();
    onSubmit({
      recipient_details: recipientDetails,
      occasion,
      relationship_type: relationship,
      budget_min_cents: Math.round(budgetMin * 100),
      budget_max_cents: Math.round(Math.max(budgetMin, budgetMax) * 100),
      vibes,
      count: 6,
      sources: includeWeb ? ["catalog", "web"] : ["catalog"],
    });
  }

  return (
    <form onSubmit={submit} className="card space-y-6 p-6 sm:p-7">
      <div>
        <label className="label">Tell us about them</label>
        <textarea
          required
          value={recipientDetails}
          onChange={(e) => setRecipientDetails(e.target.value)}
          placeholder="My sister loves hiking, cozy coffee mornings, and journaling. She just moved into a new apartment."
          rows={3}
          className="field resize-none"
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="label">Occasion</label>
          <select
            value={occasion}
            onChange={(e) => setOccasion(e.target.value)}
            className="field capitalize"
          >
            {OCCASIONS.map((o) => (
              <option key={o} value={o} className="capitalize">{o}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">Who are they to you?</label>
          <select
            value={relationship}
            onChange={(e) => setRelationship(e.target.value)}
            className="field capitalize"
          >
            {RELATIONSHIPS.map((r) => (
              <option key={r} value={r} className="capitalize">{r}</option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between">
          <label className="label mb-0">Budget</label>
          <span className="text-sm font-semibold text-brand">
            ${budgetMin} – ${Math.max(budgetMin, budgetMax)}
          </span>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-xs text-ink-muted">
            Min
            <input
              type="range" min={0} max={300} step={5} value={budgetMin}
              onChange={(e) => setBudgetMin(Number(e.target.value))}
              className="w-full accent-brand"
            />
          </label>
          <label className="text-xs text-ink-muted">
            Max
            <input
              type="range" min={0} max={300} step={5} value={budgetMax}
              onChange={(e) => setBudgetMax(Number(e.target.value))}
              className="w-full accent-brand"
            />
          </label>
        </div>
      </div>

      <div>
        <label className="label">Vibe</label>
        <div className="flex flex-wrap gap-2">
          {VIBES.map((v) => (
            <button
              type="button"
              key={v}
              onClick={() => toggleVibe(v)}
              className={vibes.includes(v) ? "chip-on" : "chip-off"}
            >
              {v}
            </button>
          ))}
        </div>
      </div>

      <label className="flex items-center gap-2.5 rounded-xl bg-brand-soft px-4 py-3 text-sm text-ink">
        <input
          type="checkbox"
          checked={includeWeb}
          onChange={(e) => setIncludeWeb(e.target.checked)}
          className="h-4 w-4 accent-brand"
        />
        Also search the web for fresh ideas
        <span className="text-ink-muted">(adds a few seconds)</span>
      </label>

      <button type="submit" className="btn-primary w-full py-3 text-base">
        {submitLabel}
      </button>
    </form>
  );
}
