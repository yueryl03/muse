"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { AssetFrame } from "@/components/studio/asset-frame";
import { primaryClass } from "@/components/studio/buttons";
import { ChoiceField } from "@/components/studio/fields";
import { PageHeader } from "@/components/studio/page-header";
import { ScoreTable, formatScore } from "@/components/studio/score-table";
import { Skeleton } from "@/components/studio/skeleton";
import {
  ApiError,
  assetFileUrl,
  compareAssets,
  fetchAssets,
  sendFeedback,
  type ApiAsset,
  type ComparisonSide,
} from "@/lib/api";
import { useStudio } from "@/lib/studio-store";

function money(side: ComparisonSide) {
  if (side.cost_usd == null) {
    return side.cost_source === "simulated" ? "Simulated" : "Not recorded";
  }
  const label = side.cost_source === "reported" ? "Recorded" : side.cost_source === "estimated" ? "Estimated" : "Recorded";
  return `$${side.cost_usd.toFixed(2)} · ${label}`;
}

export function ComparePreview() {
  const params = useSearchParams();
  const requested = params.get("campaign") ?? "";
  const { campaigns, persisted, ready, reload } = useStudio();
  const [stored, setStored] = useState<ApiAsset[]>([]);
  const [campaignId, setCampaignId] = useState(requested);
  const [comparison, setComparison] = useState<{ key: string; sides: ComparisonSide[] } | null>(null);
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    if (!persisted) return;
    let cancel = false;
    fetchAssets()
      .then((rows) => {
        if (!cancel) setStored(rows.filter((row) => row.kind === "image"));
      })
      .catch(() => {
        if (!cancel) setError("Stored images could not be loaded.");
      });
    return () => {
      cancel = true;
    };
  }, [persisted]);

  const grouped = new Map<string, ApiAsset[]>();
  for (const image of stored) {
    const current = grouped.get(image.campaign_id) ?? [];
    current.push(image);
    grouped.set(image.campaign_id, current);
  }
  const comparable = [...grouped.entries()].filter(([, images]) => images.length >= 2);
  const selectedId =
    comparable.find(([id]) => id === campaignId)?.[0] ??
    comparable.find(([id]) => id === requested)?.[0] ??
    comparable[0]?.[0] ??
    "";
  const pair = (grouped.get(selectedId) ?? []).slice(0, 2);
  const pairKey = pair.map((image) => image.id).join("|");

  const sides = comparison?.key === pairKey ? comparison.sides : null;

  useEffect(() => {
    if (!pairKey) return;
    const ids = pairKey.split("|");
    let cancel = false;
    compareAssets(ids)
      .then((body) => {
        if (!cancel) {
          setComparison({ key: pairKey, sides: body.sides });
          setError("");
        }
      })
      .catch((cause) => {
        if (!cancel) {
          setComparison(null);
          setError(cause instanceof ApiError ? cause.message : "The comparison could not be loaded.");
        }
      });
    return () => {
      cancel = true;
    };
  }, [pairKey, revision]);

  async function select(assetId: string) {
    setBusy(true);
    setError("");
    try {
      const saved = await sendFeedback(assetId, { rating: 5, selected: true, comment: "" });
      setNote(
        saved.refinement === "accepted"
          ? "Selected. The campaign is delivered."
          : "The selection was saved.",
      );
      await reload();
      setRevision((value) => value + 1);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The selection could not be saved.");
    } finally {
      setBusy(false);
    }
  }

  if (!ready) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-80 w-full" />
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        eyebrow="Comparison"
        title="Model comparison"
        lede="Two recorded stills from the same campaign, with latency, cost, and heuristic scores. Scores are judgements, not a measured review."
      />
      {!persisted ? (
        <p className="mt-8 text-sm leading-6 text-ink-muted">
          Comparison reads stored images from the studio API.
        </p>
      ) : comparable.length === 0 ? (
        <p className="mt-8 max-w-xl text-sm leading-6 text-ink-muted">
          Generate two stills for one campaign before comparing them. Nothing on this page is a sample score.
        </p>
      ) : (
        <div className="mt-8 space-y-8">
          <ChoiceField
            label="Campaign"
            value={selectedId}
            onChange={setCampaignId}
            options={comparable.map(([id]) => ({
              value: id,
              label: campaigns.find((campaign) => campaign.id === id)?.name ?? "Stored stills",
            }))}
          />
          {sides ? (
            <>
              <div className="grid gap-8 lg:grid-cols-2">
                {sides.map((side) => (
                  <div key={side.asset.id} className="space-y-4">
                    <AssetFrame
                      editId={side.asset.id}
                      src={assetFileUrl(side.asset.id)}
                      title={side.model_id ?? "Recorded still"}
                      meta={`${side.provider ?? "Recorded"} · ${side.asset.origin === "live" ? "Live" : "Sample"}`}
                      origin={side.asset.origin === "live" ? "live" : "sample"}
                    />
                    <table className="w-full text-left text-sm">
                      <tbody>
                        <tr className="border-b border-line">
                          <th className="py-2 font-normal text-ink">Latency</th>
                          <td className="py-2 text-right text-ink-muted">
                            {side.latency_ms == null ? "Not recorded" : `${side.latency_ms} ms`}
                          </td>
                        </tr>
                        <tr className="border-b border-line">
                          <th className="py-2 font-normal text-ink">API cost</th>
                          <td className="py-2 text-right text-ink-muted">{money(side)}</td>
                        </tr>
                      </tbody>
                    </table>
                    <ScoreTable scores={side.evaluation?.scores ?? null} mean={side.evaluation?.mean} />
                    <p className="text-sm leading-6 text-ink-muted">
                      {side.evaluation?.rationale ?? "No heuristic score was recorded for this image."}
                    </p>
                    <p className="text-xs leading-5 text-ink-muted">
                      Mean {formatScore(side.evaluation?.mean)}
                      {side.feedback?.selected ? " · Selected" : ""}
                    </p>
                    <button
                      type="button"
                      className={primaryClass()}
                      disabled={busy}
                      onClick={() => select(side.asset.id)}
                    >
                      Select this output
                    </button>
                  </div>
                ))}
              </div>
              <p className="text-sm leading-6 text-ink-muted">
                <Link href={`/studio/generation?campaign=${selectedId}`} className="text-bronze underline underline-offset-4">
                  Open the image studio
                </Link>
              </p>
            </>
          ) : null}
          {note ? <p className="text-sm leading-6 text-ink">{note}</p> : null}
          {error ? <p className="text-sm leading-6 text-ink">{error}</p> : null}
        </div>
      )}
    </div>
  );
}
