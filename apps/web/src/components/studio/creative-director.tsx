"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { AssetFrame } from "@/components/studio/asset-frame";
import { primaryClass, secondaryClass } from "@/components/studio/buttons";
import { AreaField } from "@/components/studio/fields";
import { PageHeader } from "@/components/studio/page-header";
import { StatusPill } from "@/components/studio/status-pill";
import { EmptyState } from "@/components/studio/empty-state";
import { Skeleton } from "@/components/studio/skeleton";
import { assetFileUrl, fetchAssets, type ApiAsset } from "@/lib/api";
import { FORMAT_LABEL, formatMoney, styleName } from "@/lib/format";
import { useStudio } from "@/lib/studio-store";
import type { CampaignStatus, CreativePlan, GenerationPrompt } from "@/lib/types";

function directionLede(status: CampaignStatus, persisted: boolean, origin: "sample" | "live") {
  if (!persisted) {
    return "Sample creative direction. Written in the browser from the brief. No model was called.";
  }
  if (origin === "live" && status !== "generating" && status !== "review" && status !== "delivered" && status !== "failed") {
    return "This direction was drafted by the planner. Approval does not start generation.";
  }
  if (status === "review" || status === "delivered") {
    return "Images for this product are saved and ready to review.";
  }
  if (status === "generating") return "An image is generating for this product.";
  if (status === "failed") return "The last image for this product was not saved.";
  return "Sample creative direction, saved with the brief. No model was called.";
}

export function CreativeDirector() {
  const params = useParams<{ id: string }>();
  const { campaigns, updatePlan, approvePlan, revisePlan, persisted, ready } = useStudio();
  const campaign = campaigns.find((item) => item.id === params.id);
  const [revisionNote, setRevisionNote] = useState("");
  const [revising, setRevising] = useState(false);
  const [revisionError, setRevisionError] = useState("");
  const [images, setImages] = useState<ApiAsset[]>([]);
  const [loadedCampaign, setLoadedCampaign] = useState("");
  const [imageError, setImageError] = useState("");
  const campaignId = campaign?.id;
  const imagesReady = !persisted || loadedCampaign === campaignId;

  useEffect(() => {
    if (!campaignId || !persisted) return;
    let cancel = false;
    fetchAssets(campaignId)
      .then((rows) => {
        if (cancel) return;
        setImages(rows.filter((row) => row.kind === "image"));
        setLoadedCampaign(campaignId);
        setImageError("");
      })
      .catch(() => {
        if (!cancel) {
          setImages([]);
          setImageError("This campaign’s images could not be loaded.");
          setLoadedCampaign(campaignId);
        }
      });
    return () => {
      cancel = true;
    };
  }, [campaignId, persisted]);

  if (!ready) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (!campaign) {
    return (
      <EmptyState
        title="This campaign is not in the studio."
        body="Check the studio list for the current campaigns."
        action={
          <Link href="/studio" className={secondaryClass()}>
            Back to studio
          </Link>
        }
      />
    );
  }

  const plan = campaign.plan;

  function commit(next: CreativePlan) {
    updatePlan(campaign!.id, next);
  }

  function editPrompt(index: number, patch: Partial<GenerationPrompt>) {
    const prompts = plan.prompts.map((prompt, promptIndex) =>
      promptIndex === index ? { ...prompt, ...patch } : prompt,
    );
    commit({ ...plan, prompts });
  }

  return (
    <div>
      <PageHeader
        eyebrow="Creative direction"
        title={campaign.name}
        lede={directionLede(campaign.status, persisted, plan.origin)}
        action={<StatusPill status={campaign.status} />}
      />

      <section className="mt-8">
        <h2 className="font-display text-2xl tracking-tight">Images</h2>
        {!imagesReady ? (
          <Skeleton className="mt-6 h-64 w-full max-w-sm" />
        ) : imageError ? <p role="alert" className="mt-4 text-sm">{imageError}</p> : images.length && persisted ? (
          <ul className="mt-6 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
            {images.map((image) => (
              <li key={image.id}>
                <AssetFrame
                  editId={image.id}
                  src={assetFileUrl(image.id)}
                  title={campaign.name}
                  meta={`${image.width ?? "—"}×${image.height ?? "—"}`}
                  origin={image.origin === "live" ? "live" : "sample"}
                />
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-4 max-w-xl text-sm leading-6 text-ink-muted">
            No image is stored for this product yet.
            {persisted && plan.status === "approved" ? (
              <>
                {" "}
                <Link
                  href={`/studio/generation?campaign=${campaign.id}`}
                  className="text-bronze underline underline-offset-4"
                >
                  Generate an image
                </Link>
                .
              </>
            ) : null}
          </p>
        )}
      </section>

      <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
        <aside className="border border-line bg-elevated p-5">
          <h2 className="text-xs tracking-[0.16em] text-bronze uppercase">Brief</h2>
          <dl className="mt-4 space-y-4 text-sm">
            <BriefItem label="Product" value={campaign.productDescription} />
            <BriefItem label="Brand" value={campaign.brandIdentity} />
            <BriefItem label="Audience" value={campaign.targetAudience} />
            <BriefItem label="Objective" value={campaign.marketingObjective} />
            <BriefItem label="Style" value={styleName(campaign.creativeStyle)} />
            <BriefItem label="Ratio" value={campaign.aspectRatio} />
            <BriefItem label="Format" value={FORMAT_LABEL[campaign.outputFormat]} />
            <BriefItem label="Budget" value={formatMoney(campaign.budgetUsd)} />
            <BriefItem
              label="References"
              value={
                campaign.referenceNames.length
                  ? campaign.referenceNames.join(", ")
                  : "None attached"
              }
            />
          </dl>
        </aside>

        <div className="space-y-6">
          <AreaField
            label="Campaign concept"
            value={plan.concept}
            onChange={(event) => commit({ ...plan, concept: event.target.value })}
          />
          <AreaField
            label="Creative rationale"
            value={plan.rationale}
            onChange={(event) => commit({ ...plan, rationale: event.target.value })}
          />
          <AreaField
            label="Visual direction"
            value={plan.visualDirection}
            onChange={(event) =>
              commit({ ...plan, visualDirection: event.target.value })
            }
          />
          <AreaField
            label="Suggested composition"
            value={plan.composition}
            onChange={(event) =>
              commit({ ...plan, composition: event.target.value })
            }
          />
          <AreaField
            label="Lighting"
            value={plan.lighting}
            onChange={(event) => commit({ ...plan, lighting: event.target.value })}
          />
          <div>
            <p className="text-sm font-medium">Colour palette</p>
            <div className="mt-3 flex gap-2">
              {plan.palette.map((colour) => (
                <span
                  key={colour}
                  className="size-8 border border-line"
                  style={{ background: colour }}
                  title={colour}
                />
              ))}
            </div>
            <input
              aria-label="Palette values"
              value={plan.palette.join(", ")}
              onChange={(event) =>
                commit({
                  ...plan,
                  palette: event.target.value
                    .split(",")
                    .map((colour) => colour.trim())
                    .filter(Boolean),
                })
              }
              className="mt-3 h-10 w-full rounded-sm border border-line bg-elevated px-3 text-sm"
            />
          </div>

          <div>
            <h2 className="font-display text-2xl tracking-tight">Recommended models</h2>
            <ul className="mt-3">
              {plan.recommendedModels.map((model) => (
                <li key={model.modelId} className="border-t border-line py-3 text-sm">
                  <p className="text-ink">
                    {model.provider} · {model.modelId}
                  </p>
                  <p className="mt-1 text-ink-muted">{model.reason}</p>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-8">
            <h2 className="font-display text-2xl tracking-tight">Prompts</h2>
            {plan.prompts.map((prompt, index) => (
              <div key={`${prompt.modelId}-${index}`} className="space-y-4 border-t border-line pt-4">
                <p className="text-xs tracking-[0.14em] text-bronze uppercase">
                  {prompt.provider} · {prompt.modelId}
                </p>
                <AreaField
                  label="Generation prompt"
                  value={prompt.positivePrompt}
                  onChange={(event) =>
                    editPrompt(index, { positivePrompt: event.target.value })
                  }
                />
                <AreaField
                  label="Negative prompt"
                  value={prompt.negativePrompt}
                  onChange={(event) =>
                    editPrompt(index, { negativePrompt: event.target.value })
                  }
                />
                <p className="text-xs leading-5 text-ink-muted">
                  {plan.origin === "live" && !prompt.negativePrompt
                    ? "This model does not take a negative prompt, so none is stored."
                    : "A sample negative prompt. A live adapter sends it only when that model documents the field."}
                </p>
              </div>
            ))}
          </div>

          <div className="flex flex-col gap-4 border-t border-line pt-6 sm:flex-row sm:items-center">
            <button
              type="button"
              className={primaryClass()}
              onClick={() => approvePlan(campaign.id)}
            >
              Approve plan
            </button>
            {plan.status === "approved" ? (
              <p className="text-sm text-ink-muted">
                {persisted ? (
                  <>
                    Approved and saved.{" "}
                    <Link
                      href={`/studio/generation?campaign=${campaign.id}`}
                      className="text-bronze underline underline-offset-4"
                    >
                      Open generation
                    </Link>
                    . Starting an image is a separate step.
                  </>
                ) : (
                  "Approved in this browser. Save the brief to the studio before generating an image."
                )}
              </p>
            ) : (
              <p className="text-sm text-ink-muted">
                Editing keeps the plan in review. Approval does not start generation.
              </p>
            )}
          </div>
          {persisted && plan.id ? (
            <RevisionControl
              used={campaign.revisionsUsed ?? 0}
              max={campaign.revisionsMax ?? 2}
              note={revisionNote}
              pending={revising}
              error={revisionError}
              onNote={setRevisionNote}
              onRevise={async () => {
                setRevising(true);
                setRevisionError("");
                try {
                  await revisePlan(campaign.id, revisionNote);
                  setRevisionNote("");
                } catch (cause) {
                  setRevisionError(
                    cause instanceof Error ? cause.message : "The direction could not be revised.",
                  );
                } finally {
                  setRevising(false);
                }
              }}
            />
          ) : null}
        </div>
      </div>
    </div>
  );
}

function RevisionControl({
  used,
  max,
  note,
  pending,
  error,
  onNote,
  onRevise,
}: {
  used: number;
  max: number;
  note: string;
  pending: boolean;
  error: string;
  onNote: (value: string) => void;
  onRevise: () => void;
}) {
  const remaining = Math.max(max - used, 0);
  return (
    <div className="space-y-3 border-t border-line pt-6">
      <p className="text-sm text-ink-muted">
        {remaining > 0
          ? `${remaining} of ${max} planner revisions remaining. A revision does not generate an image.`
          : "This direction has already been revised twice."}
      </p>
      {remaining > 0 ? (
        <>
          <AreaField
            label="Revision note"
            value={note}
            onChange={(event) => onNote(event.target.value)}
          />
          <button type="button" className={secondaryClass()} disabled={pending} onClick={onRevise}>
            {pending ? "Revising…" : "Revise direction"}
          </button>
        </>
      ) : null}
      {error ? <p className="text-sm text-ink">{error}</p> : null}
    </div>
  );
}

function BriefItem({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs text-ink-muted">{label}</dt>
      <dd className="mt-1 text-ink">{value || "—"}</dd>
    </div>
  );
}
