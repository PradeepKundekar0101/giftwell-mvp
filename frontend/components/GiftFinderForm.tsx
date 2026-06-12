"use client";

import { useState } from "react";
import type { RecommendationRequest } from "@/lib/types";

const OCCASIONS = [
  "birthday",
  "christmas",
  "anniversary",
  "wedding",
  "housewarming",
  "graduation",
  "thank you",
  "mothers day",
  "fathers day",
  "get well",
];

const RELATIONSHIPS = [
  "friend",
  "partner",
  "mom",
  "dad",
  "sibling",
  "colleague",
  "grandparent",
  "kid",
  "teen",
];

const VIBES = [
  "cozy",
  "minimalist",
  "luxurious",
  "playful",
  "outdoorsy",
  "techie",
  "artistic",
  "wholesome",
  "adventurous",
  "relaxing",
  "foodie",
  "sporty",
  "sentimental",
];

export function GiftFinderForm({
  onSubmit,
  loading,
}: {
  onSubmit: (body: Partial<RecommendationRequest>) => void;
  loading: boolean;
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
      budget_max_cents: Math.round(budgetMax * 100),
      vibes,
      count: 6,
      sources: includeWeb ? ["catalog", "web"] : ["catalog"],
    });
  }

  return (
    <form onSubmit={submit} className="card space-y-5 p-6">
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
              <option key={o} value={o} className="capitalize">
                {o}
              </option>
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
              <option key={r} value={r} className="capitalize">
                {r}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="label">Min budget (${budgetMin})</label>
          <input
            type="range"
            min={0}
            max={300}
            step={5}
            value={budgetMin}
            onChange={(e) => setBudgetMin(Number(e.target.value))}
            className="w-full accent-rose"
          />
        </div>
        <div>
          <label className="label">Max budget (${budgetMax})</label>
          <input
            type="range"
            min={0}
            max={300}
            step={5}
            value={budgetMax}
            onChange={(e) => setBudgetMax(Number(e.target.value))}
            className="w-full accent-rose"
          />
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
              className={`rounded-full px-3 py-1.5 text-sm capitalize transition ${
                vibes.includes(v)
                  ? "bg-rose text-white"
                  : "border border-ink/15 bg-white text-ink/70 hover:border-rose"
              }`}
            >
              {v}
            </button>
          ))}
        </div>
      </div>

      <label className="flex items-center gap-2 text-sm text-ink/70">
        <input
          type="checkbox"
          checked={includeWeb}
          onChange={(e) => setIncludeWeb(e.target.checked)}
          className="h-4 w-4 accent-rose"
        />
        Also search the web for fresh ideas (adds a few seconds)
      </label>

      <button type="submit" disabled={loading} className="btn-primary w-full">
        {loading ? "Curating gifts…" : "Find gifts"}
      </button>
    </form>
  );
}
