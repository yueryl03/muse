"use client";

import { AssetFrame } from "@/components/studio/asset-frame";
import { PageHeader } from "@/components/studio/page-header";
import { Skeleton } from "@/components/studio/skeleton";
import { useStudio } from "@/lib/studio-store";

export function GenerationPreview() {
  const { campaigns } = useStudio();
  const asset = campaigns.flatMap((campaign) => campaign.assets)[0];

  return (
    <div>
      <PageHeader
        eyebrow="Generation"
        title="Image studio"
        lede="Live image generation connects in a later milestone. The frame below is a labelled sample."
      />
      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1.2fr)_minmax(260px,0.6fr)]">
        {asset ? (
          <AssetFrame
            still={asset.still}
            title={asset.title}
            meta={`${asset.modelId} · ${asset.ratio}`}
          />
        ) : null}
        <div className="space-y-4">
          <p className="text-xs tracking-[0.14em] text-bronze uppercase">
            Generation progress
          </p>
          <Skeleton className="h-3 w-full" />
          <Skeleton className="h-3 w-2/3" />
          <p className="text-sm leading-6 text-ink-muted">
            Progress, cancellation, and regeneration appear here when a job is
            running. No job is queued in this milestone.
          </p>
        </div>
      </div>
    </div>
  );
}
