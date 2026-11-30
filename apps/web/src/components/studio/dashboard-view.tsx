"use client";

import Link from "next/link";
import { AssetFrame } from "@/components/studio/asset-frame";
import { primaryClass } from "@/components/studio/buttons";
import { Metric } from "@/components/studio/metric";
import { PageHeader } from "@/components/studio/page-header";
import { StatusPill } from "@/components/studio/status-pill";
import { UsageChart } from "@/components/studio/usage-chart";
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
  const { campaigns } = useStudio();
  const assets = campaigns.flatMap((campaign) =>
    campaign.assets.map((asset) => ({ ...asset, campaign: campaign.name })),
  );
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
        lede="Recent campaigns, sample assets, and simulated generation activity."
        action={
          <Link href="/studio/campaigns/new" className={primaryClass()}>
            New campaign
          </Link>
        }
      />

      <section className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Campaigns" value={String(campaigns.length)} source="Simulated" />
        <Metric label="Sample assets" value={String(assets.length)} source="Simulated" />
        <Metric label="Spend" value="$48.20" source="Simulated" />
        <Metric label="Mean latency" value="11.2s" source="Simulated" />
      </section>

      <section className="mt-14 grid items-start gap-12 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,22rem)]">
        <div className="min-w-0">
          <h2 className="font-display text-2xl tracking-tight">Recent campaigns</h2>
          <ul className="mt-4">
            {campaigns.map((campaign) => (
              <li key={campaign.id} className="border-t border-line">
                <Link
                  href={`/studio/campaigns/${campaign.id}`}
                  className="grid gap-2 py-4 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_auto_auto] sm:items-center sm:gap-4"
                >
                  <span className="text-ink">{campaign.name}</span>
                  <span className="text-sm text-ink-muted">
                    {styleName(campaign.creativeStyle)}
                  </span>
                  <StatusPill status={campaign.status} />
                  <span className="text-sm text-ink-muted">
                    {formatWhen(campaign.updatedAt)}
                  </span>
                </Link>
              </li>
            ))}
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
        <div className="flex items-baseline justify-between gap-3">
          <h2 className="font-display text-2xl tracking-tight">Generated assets</h2>
          <span className="text-xs tracking-[0.12em] text-bronze uppercase">
            Sample
          </span>
        </div>
        <div className="mt-6 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
          {assets.map((asset) => (
            <AssetFrame
              key={asset.id}
              still={asset.still}
              title={asset.title}
              meta={`${asset.modelId} · ${asset.ratio}`}
              ratio={ratioValue[asset.ratio]}
            />
          ))}
        </div>
      </section>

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
