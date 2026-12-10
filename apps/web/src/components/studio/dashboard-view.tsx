"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { AssetFrame } from "@/components/studio/asset-frame";
import { primaryClass } from "@/components/studio/buttons";
import { Metric } from "@/components/studio/metric";
import { PageHeader } from "@/components/studio/page-header";
import { StatusPill } from "@/components/studio/status-pill";
import { UsageChart } from "@/components/studio/usage-chart";
import { assetFileUrl, fetchAssets, type ApiAsset } from "@/lib/api";
import { simulatedUsage } from "@/lib/campaigns";
import { formatWhen, styleName } from "@/lib/format";
import { useStudio } from "@/lib/studio-store";

const ratioValue: Record<string, string> = {
  "1:1": "1 / 1",
  "4:5": "4 / 5",
  "3:4": "3 / 4",
  "16:9": "16 / 9",
  "9:16": "9 / 16",
};

export function DashboardView() {
  const { campaigns, persisted } = useStudio();
  const [stored, setStored] = useState<ApiAsset[]>([]);
  const samples = campaigns.flatMap((campaign) =>
    campaign.assets.map((asset) => ({ ...asset, campaign: campaign.name })),
  );
  const latestByCampaign = new Map<string, ApiAsset>();
  for (const image of stored) {
    if (!latestByCampaign.has(image.campaign_id)) latestByCampaign.set(image.campaign_id, image);
  }
  const names = new Map(campaigns.map((campaign) => [campaign.id, campaign.name]));

  useEffect(() => {
    if (!persisted) return;
    let cancel = false;
    fetchAssets()
      .then((rows) => {
        if (!cancel) setStored(rows.filter((row) => row.kind === "image"));
      })
      .catch(() => undefined);
    return () => {
      cancel = true;
    };
  }, [persisted]);
  const activity = campaigns
    .flatMap((campaign) =>
      campaign.activity.map((item) => ({
        ...item,
        campaign: campaign.name,
        id: campaign.id,
      })),
    )
    .sort((a, b) => (a.at < b.at ? 1 : -1))
    .slice(0, 6);

  return (
    <div>
      <PageHeader
        eyebrow="Workspace"
        title="Studio"
        lede={
          persisted
            ? "Campaigns are saved in the studio. Sample pictures and spend figures are still simulated."
            : "Recent campaigns, sample assets, and simulated generation activity."
        }
        action={
          <Link href="/studio/campaigns/new" className={primaryClass()}>
            New campaign
          </Link>
        }
      />

      <section className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <Metric
          label="Campaigns"
          value={String(campaigns.length)}
          source={persisted ? "Recorded" : "Simulated"}
        />
        <Metric label="Sample assets" value={String(samples.length)} source="Simulated" />
        <Metric label="Spend" value="$48.20" source="Simulated" />
        <Metric label="Mean latency" value="11.2s" source="Simulated" />
      </section>

      <section className="mt-14 grid items-start gap-12 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,22rem)]">
        <div className="min-w-0">
          <h2 className="font-display text-2xl tracking-tight">Recent campaigns</h2>
          <ul className="mt-4">
            {campaigns.map((campaign) => {
              const thumb = latestByCampaign.get(campaign.id);
              return (
              <li key={campaign.id} className="border-t border-line">
                <Link
                  href={`/studio/campaigns/${campaign.id}`}
                  className="grid gap-2 py-4 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_auto_auto] sm:items-center sm:gap-4"
                >
                  <span className="flex items-center gap-3 text-ink">
                    {thumb ? (
                      <Image unoptimized width={48} height={48}
                        src={assetFileUrl(thumb.id)}
                        alt=""
                        className="size-12 shrink-0 border border-line object-cover"
                      />
                    ) : null}
                    {campaign.name}
                  </span>
                  <span className="text-sm text-ink-muted">
                    {styleName(campaign.creativeStyle)}
                  </span>
                  <StatusPill status={campaign.status} />
                  <span className="text-sm text-ink-muted">
                    {formatWhen(campaign.updatedAt)}
                  </span>
                </Link>
              </li>
              );
            })}
          </ul>
        </div>
        <div className="min-w-0">
          <div className="flex items-baseline justify-between gap-3">
            <h2 className="font-display text-2xl tracking-tight">Model usage</h2>
            <span className="text-xs tracking-[0.12em] text-bronze uppercase">
              Simulated
            </span>
          </div>
          <p className="mt-2 text-sm leading-6 text-ink-muted">
            Seedream 18, FLUX.2 pro 11, Seedance 4. These counts are simulated.
          </p>
          <div className="mt-4 w-full min-w-0 overflow-hidden">
            <UsageChart data={simulatedUsage} />
          </div>
        </div>
      </section>

      <section className="mt-14">
        <h2 className="font-display text-2xl tracking-tight">Generated assets</h2>
        {stored.length ? (
          <ul className="mt-6 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
            {stored.map((image) => (
              <li key={image.id}>
                <Link href={`/studio/campaigns/${image.campaign_id}`}>
                  <AssetFrame
                    src={assetFileUrl(image.id)}
                    title={names.get(image.campaign_id) ?? "Stored still"}
                    meta={`${image.width ?? "—"}×${image.height ?? "—"}`}
                    origin={image.origin === "live" ? "live" : "sample"}
                  />
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-4 text-sm leading-6 text-ink-muted">
            Images appear here after a generation is saved for a product.
          </p>
        )}
      </section>

      {samples.length ? (
        <section className="mt-14">
          <h2 className="font-display text-2xl tracking-tight">Sample</h2>
          <div className="mt-6 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
            {samples.map((asset) => (
              <AssetFrame
                key={asset.id}
                still={asset.still}
                title={`${asset.campaign} · ${asset.title}`}
                meta={`${asset.modelId} · ${asset.ratio}`}
                ratio={ratioValue[asset.ratio]}
              />
            ))}
          </div>
        </section>
      ) : null}

      <section className="mt-14">
        <h2 className="font-display text-2xl tracking-tight">Generation activity</h2>
        <ol className="mt-4">
          {activity.map((item) => (
            <li
              key={`${item.id}-${item.at}`}
              className="grid gap-1 border-t border-line py-4 sm:grid-cols-[7rem_1fr]"
            >
              <span className="text-sm text-ink-muted">{formatWhen(item.at)}</span>
              <p className="text-sm text-ink">
                <Link href={`/studio/campaigns/${item.id}`} className="underline decoration-line underline-offset-4">
                  {item.campaign}
                </Link>
                <span className="text-ink-muted"> — {item.text}</span>
              </p>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}
