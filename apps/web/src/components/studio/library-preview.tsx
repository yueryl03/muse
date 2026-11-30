"use client";

import { AssetFrame } from "@/components/studio/asset-frame";
import { PageHeader } from "@/components/studio/page-header";
import { useStudio } from "@/lib/studio-store";

export function LibraryPreview() {
  const { campaigns } = useStudio();
  const assets = campaigns.flatMap((campaign) =>
    campaign.assets.map((asset) => ({
      ...asset,
      campaign: campaign.name,
      prompt: campaign.plan.prompts[0]?.positivePrompt ?? "",
    })),
  );

  return (
    <div>
      <PageHeader
        eyebrow="Library"
        title="Asset library"
        lede="Search, campaign filters, favourites, and downloads arrive with the library milestone. These frames are the sample set."
      />
      <ul className="mt-8 grid gap-8 sm:grid-cols-2">
        {assets.map((asset) => (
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
    </div>
  );
}
