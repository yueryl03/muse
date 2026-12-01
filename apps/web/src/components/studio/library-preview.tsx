"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AssetFrame } from "@/components/studio/asset-frame";
import { PageHeader } from "@/components/studio/page-header";
import { assetFileUrl, fetchAssets, fetchCampaigns, type ApiAsset } from "@/lib/api";
import { useStudio } from "@/lib/studio-store";

export function LibraryPreview() {
  const { campaigns } = useStudio();
  const [stored, setStored] = useState<ApiAsset[]>([]);
  const [names, setNames] = useState<Record<string, string>>({});
  const samples = campaigns.flatMap((campaign) =>
    campaign.assets.map((asset) => ({
      ...asset,
      campaign: campaign.name,
      prompt: campaign.plan.prompts[0]?.positivePrompt ?? "",
    })),
  );
  const groups = new Map<string, ApiAsset[]>();
  for (const image of stored) {
    const current = groups.get(image.campaign_id) ?? [];
    current.push(image);
    groups.set(image.campaign_id, current);
  }

  useEffect(() => {
    let cancel = false;
    Promise.all([fetchAssets(), fetchCampaigns()])
      .then(([assets, rows]) => {
        if (cancel) return;
        setStored(assets.filter((asset) => asset.kind === "image"));
        setNames(Object.fromEntries(rows.map((row) => [row.id, row.name])));
      })
      .catch(() => undefined);
    return () => {
      cancel = true;
    };
  }, []);

  return (
    <div>
      <PageHeader
        eyebrow="Library"
        title="Asset library"
        lede={
          stored.length
            ? "Stored images grouped by product, with the labelled sample set underneath."
            : "Search, campaign filters, favourites, and downloads arrive with the library milestone. These frames are the sample set."
        }
      />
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
