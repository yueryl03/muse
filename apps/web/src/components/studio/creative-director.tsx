"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { primaryClass, secondaryClass } from "@/components/studio/buttons";
import { AreaField } from "@/components/studio/fields";
import { PageHeader } from "@/components/studio/page-header";
import { StatusPill } from "@/components/studio/status-pill";
import { EmptyState } from "@/components/studio/empty-state";
import { FORMAT_LABEL, formatMoney, styleName } from "@/lib/format";
import { useStudio } from "@/lib/studio-store";
import type { CreativePlan, GenerationPrompt } from "@/lib/types";

export function CreativeDirector() {
  const params = useParams<{ id: string }>();
  const { campaigns, updatePlan, approvePlan } = useStudio();
  const campaign = campaigns.find((item) => item.id === params.id);

  if (!campaign) {
    return (
      <EmptyState
        title="This campaign is not in the studio."
        body="It may have been cleared with this browser session."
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
        lede="Sample creative direction. Written in the browser from the brief. No model was called."
        action={<StatusPill status={campaign.status} />}
      />

      <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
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
                  Sample negative prompt. A live adapter sends it only when that
                  model documents the field.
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
                Approved in this browser. Image generation is not connected, so
                no provider was called.
              </p>
            ) : (
              <p className="text-sm text-ink-muted">
                Editing keeps the plan in review. Approval does not start generation.
              </p>
            )}
          </div>
        </div>
      </div>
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
