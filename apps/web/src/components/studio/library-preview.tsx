"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AssetFrame } from "@/components/studio/asset-frame";
import { PageHeader } from "@/components/studio/page-header";
import { assetFileUrl, fetchAssets, type ApiAsset } from "@/lib/api";
import { useStudio } from "@/lib/studio-store";

export function LibraryPreview() {
  const { campaigns } = useStudio();
  const [stored, setStored] = useState<ApiAsset[]>([]);
  const names = Object.fromEntries(campaigns.map((row) => [row.id, row.name]));
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const query = search.trim().toLowerCase();
  const samples = campaigns.flatMap((campaign) =>
    campaign.assets.map((asset) => ({
      ...asset,
      campaign: campaign.name,
      prompt: campaign.plan.prompts[0]?.positivePrompt ?? "",
    })),
  ).filter((asset) => `${asset.campaign} ${asset.title}`.toLowerCase().includes(query));
  const groups = new Map<string, ApiAsset[]>();
  for (const image of stored) {
    if (!(names[image.campaign_id] ?? "Stored stills").toLowerCase().includes(query)) continue;
    const current = groups.get(image.campaign_id) ?? [];
    current.push(image);
    groups.set(image.campaign_id, current);
  }

  useEffect(() => {
    let cancel = false;
    fetchAssets()
      .then((assets) => {
        if (cancel) return;
        setStored(assets.filter((asset) => asset.kind === "image"));
        setError("");
      })
      .catch(() => { if (!cancel) setError("Stored images could not be loaded."); })
      .finally(() => { if (!cancel) setLoading(false); });
    return () => {
      cancel = true;
    };
  }, [attempt]);

  return (
    <div>
      <PageHeader
        eyebrow="Library"
        title="Asset library"
        lede="Find a product image and open its layers to create a new version."
      />
      <input type="search" aria-label="Search images" placeholder="Search by campaign or sample title"
        className="mt-6 h-10 w-full max-w-md border border-line bg-elevated px-3 text-sm"
        value={search} onChange={(e) => setSearch(e.target.value)} />
      {loading && <p className="mt-4 text-sm" role="status">Loading stored images…</p>}
      {error && <p className="mt-4 text-sm" role="alert">{error}{" "}
        <button className="text-bronze underline" onClick={() => { setLoading(true); setError(""); setAttempt(attempt + 1); }}>Retry</button></p>}
      {!loading && !error && !groups.size && !samples.length && <p className="mt-4 text-sm">{query ? "No matching images." : "Generate a still to start your library."}</p>}
      {[...groups.entries()].map(([campaignId, images]) => (
        <section key={campaignId} className="mt-10">
          <h2 className="font-display text-2xl tracking-tight">
            <Link
              href={`/studio/campaigns/${campaignId}`}
              className="underline decoration-line underline-offset-4"
            >
              {names[campaignId] ?? "Stored stills"}
            </Link>
          </h2>
          <ul className="mt-6 grid gap-8 sm:grid-cols-2">
            {images.map((image) => (
              <li key={image.id}>
                <AssetFrame
                  editId={image.id}
                  src={assetFileUrl(image.id)}
                  title={names[campaignId] ?? "Stored still"}
                  meta={`${image.width ?? "—"}×${image.height ?? "—"}`}
                  origin={image.origin === "live" ? "live" : "sample"}
                />
              </li>
            ))}
          </ul>
        </section>
      ))}
      {samples.length ? (
        <section className="mt-14">
          <h2 className="font-display text-2xl tracking-tight">Sample</h2>
          <ul className="mt-6 grid gap-8 sm:grid-cols-2">
            {samples.map((asset) => (
              <li key={asset.id} className="space-y-3">
                <AssetFrame
                  still={asset.still}
                  title={`${asset.campaign} · ${asset.title}`}
                  meta={`${asset.modelId} · ${asset.ratio}`}
                />
                <p className="text-sm leading-6 text-ink-muted">{asset.prompt}</p>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
