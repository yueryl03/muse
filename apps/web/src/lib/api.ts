import { sampleCampaigns } from "@/lib/campaigns";
import { buildSamplePlan } from "@/lib/plan";
import type {
  ActivityItem,
  AspectRatio,
  Campaign,
  CampaignDraft,
  CampaignStatus,
  CreativePlan,
  OutputFormat,
  PlanStatus,
  StyleId,
} from "@/lib/types";

const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type ApiPrompt = {
  provider: string;
  model_id: string;
  positive_prompt: string;
  negative_prompt: string | null;
};

type ApiPlan = {
  id: string;
  version: number;
  status: string;
  origin: string;
  concept: string;
  rationale: string;
  visual_direction: string;
  composition: string;
  lighting: string;
  palette: string[];
  recommended_models: { provider: string; model_id: string; reason: string }[];
  prompts: ApiPrompt[];
  created_at: string;
};

type ApiReference = {
  id: string;
  filename: string;
  content_type: string;
  width: number | null;
  height: number | null;
  byte_size: number;
  created_at: string;
};

export type ApiCampaign = {
  id: string;
  workspace_id: string;
  name: string;
  status: CampaignStatus;
  product_description: string;
  brand_identity: string;
  target_audience: string;
  marketing_objective: string;
  creative_style: StyleId;
  aspect_ratio: AspectRatio;
  output_format: OutputFormat;
  budget_limit_usd: number;
  created_at: string;
  updated_at: string;
  references: ApiReference[];
  plan: ApiPlan | null;
  revisions_used?: number;
  revisions_max?: number;
};

const sampleById = new Map(sampleCampaigns.map((campaign) => [campaign.id, campaign]));

async function requestResponse(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  if (init?.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${base}${path}`, { ...init, headers });
  if (!response.ok) {
    let message = "The studio could not complete that request.";
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // The response had no JSON body.
    }
    throw new ApiError(response.status, message);
  }
  return response;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  return (await requestResponse(path, init)).json() as Promise<T>;
}

export function planPayload(plan: CreativePlan) {
  return {
    concept: plan.concept,
    rationale: plan.rationale,
    visual_direction: plan.visualDirection,
    composition: plan.composition,
    lighting: plan.lighting,
    palette: plan.palette,
    recommended_models: plan.recommendedModels.map((model) => ({
      provider: model.provider,
      model_id: model.modelId,
      reason: model.reason,
    })),
    prompts: plan.prompts.map((prompt) => ({
      provider: prompt.provider,
      model_id: prompt.modelId,
      positive_prompt: prompt.positivePrompt,
      negative_prompt: prompt.negativePrompt.trim() ? prompt.negativePrompt : null,
    })),
    status: plan.status === "draft" ? "draft" : "pending_approval",
  };
}

function mapPlan(plan: ApiPlan): CreativePlan {
  const status: PlanStatus =
    plan.status === "draft" || plan.status === "approved" || plan.status === "pending_approval"
      ? plan.status
      : "pending_approval";
  return {
    id: plan.id,
    version: plan.version,
    origin: plan.origin === "live" ? "live" : "sample",
    status,
    concept: plan.concept,
    rationale: plan.rationale,
    visualDirection: plan.visual_direction,
    composition: plan.composition,
    lighting: plan.lighting,
    palette: plan.palette,
    recommendedModels: plan.recommended_models.map((model) => ({
      provider: model.provider,
      modelId: model.model_id,
      reason: model.reason,
    })),
    prompts: plan.prompts.map((prompt) => ({
      provider: prompt.provider,
      modelId: prompt.model_id,
      positivePrompt: prompt.positive_prompt,
      negativePrompt: prompt.negative_prompt ?? "",
    })),
  };
}

function activityFor(row: ApiCampaign, plan: CreativePlan): ActivityItem[] {
  const items: ActivityItem[] = [];
  if (plan.id && plan.status === "approved") {
    items.push({
      at: row.updated_at,
      text: "Plan approved. No generation job was created.",
    });
  } else if (plan.id) {
    items.push({
      at: row.updated_at,
      text:
        plan.origin === "live"
          ? "Creative direction drafted from the brief. No image was generated."
          : "Sample creative direction saved with the brief. No model was called.",
    });
  }
  items.push({ at: row.created_at, text: "Brief saved." });
  return items;
}

export function toCampaign(row: ApiCampaign): Campaign {
  const sample = sampleById.get(row.id);
  const referenceNames = row.references.map((item) => item.filename);
  const plan =
    row.plan != null
      ? mapPlan(row.plan)
      : (sample?.plan ??
        buildSamplePlan({
          name: row.name,
          productDescription: row.product_description,
          brandIdentity: row.brand_identity,
          targetAudience: row.target_audience,
          marketingObjective: row.marketing_objective,
          creativeStyle: row.creative_style,
          aspectRatio: row.aspect_ratio,
          outputFormat: row.output_format,
          budgetUsd: row.budget_limit_usd,
          referenceNames,
        }));
  const unchangedSample =
    sample != null && sample.status === row.status && sample.plan.status === plan.status;
  return {
    id: row.id,
    name: row.name,
    status: row.status,
    productDescription: row.product_description,
    brandIdentity: row.brand_identity,
    targetAudience: row.target_audience,
    marketingObjective: row.marketing_objective,
    creativeStyle: row.creative_style,
    aspectRatio: row.aspect_ratio,
    outputFormat: row.output_format,
    budgetUsd: row.budget_limit_usd,
    referenceNames: referenceNames.length ? referenceNames : (sample?.referenceNames ?? []),
    updatedAt: row.updated_at,
    assets: sample?.assets ?? [],
    plan,
    activity: unchangedSample ? sample.activity : activityFor(row, plan),
    revisionsUsed: row.revisions_used ?? 0,
    revisionsMax: row.revisions_max ?? 2,
  };
}

export function fetchCampaigns() {
  return request<ApiCampaign[]>("/v1/campaigns");
}

export function createCampaignRequest(draft: CampaignDraft) {
  return request<ApiCampaign>("/v1/campaigns", {
    method: "POST",
    body: JSON.stringify({
      name: draft.name,
      product_description: draft.productDescription,
      brand_identity: draft.brandIdentity,
      target_audience: draft.targetAudience,
      marketing_objective: draft.marketingObjective,
      creative_style: draft.creativeStyle,
      aspect_ratio: draft.aspectRatio,
      output_format: draft.outputFormat,
      budget_limit_usd: draft.budgetUsd,
    }),
  });
}

export function uploadReference(campaignId: string, file: File) {
  const body = new FormData();
  body.append("file", file);
  return request<ApiReference>(`/v1/campaigns/${campaignId}/references`, {
    method: "POST",
    body,
  });
}

export function draftPlan(campaignId: string) {
  return request<ApiCampaign>(`/v1/campaigns/${campaignId}/plan/draft`, { method: "POST" });
}

export function revisePlanRequest(planId: string, note: string) {
  return request<ApiCampaign>(`/v1/plans/${planId}/revise`, {
    method: "POST",
    body: JSON.stringify({ note }),
  });
}

export function savePlan(campaignId: string, plan: CreativePlan) {
  return request<ApiCampaign>(`/v1/campaigns/${campaignId}/plan`, {
    method: "POST",
    body: JSON.stringify(planPayload(plan)),
  });
}

export function updatePlanRequest(planId: string, plan: CreativePlan) {
  return request<ApiCampaign>(`/v1/plans/${planId}`, {
    method: "PATCH",
    body: JSON.stringify(planPayload(plan)),
  });
}

export function approvePlanRequest(planId: string) {
  return request<ApiCampaign>(`/v1/plans/${planId}/approve`, { method: "POST" });
}

export type ApiJob = {
  parameters: Record<string, unknown>;
  id: string;
  campaign_id: string;
  status: string;
  provider: string;
  model_id: string;
  prompt_snapshot: string;
  error_message: string | null;
  cost_source: string | null;
  actual_cost_usd: number | null;
  created_at: string;
};

export type ApiAsset = {
  id: string;
  campaign_id: string;
  job_id: string | null;
  kind: string;
  origin: string;
  mime_type: string;
  width: number | null;
  height: number | null;
  created_at: string;
};

export function assetFileUrl(assetId: string) {
  return `${base}/v1/assets/${assetId}/file`;
}

export function createGeneration(
  body: {
    campaign_id: string;
    provider: string;
    model_id: string;
    modality: "image";
    prompt_snapshot: string;
  },
  idempotencyKey: string,
) {
  return request<ApiJob>("/v1/generations", {
    method: "POST",
    headers: { "Idempotency-Key": idempotencyKey },
    body: JSON.stringify(body),
  });
}

export function fetchJob(jobId: string) {
  return request<ApiJob>(`/v1/jobs/${jobId}`);
}

export function fetchJobs(campaignId: string) {
  return request<ApiJob[]>(`/v1/jobs?campaign_id=${encodeURIComponent(campaignId)}`);
}

export function cancelJob(jobId: string) {
  return request<ApiJob>(`/v1/jobs/${jobId}/cancel`, { method: "POST" });
}

export function fetchAssets(campaignId?: string) {
  const query = campaignId ? `?campaign_id=${encodeURIComponent(campaignId)}` : "";
  return request<ApiAsset[]>(`/v1/assets${query}`);
}

export type HeuristicScores = {
  prompt_adherence: number;
  product_fidelity: number;
  brand_consistency: number;
  composition: number;
  aesthetic_quality: number;
  channel_suitability: number;
};

export type ApiEvaluation = {
  id: string;
  asset_id: string;
  evaluator_model: string;
  heuristic: boolean;
  scores: HeuristicScores;
  mean: number;
  passed: boolean;
  rationale: string;
  created_at: string;
};

export type ApiFeedback = {
  id: string;
  asset_id: string;
  rating: number;
  selected: boolean;
  comment: string;
  created_at: string;
  campaign_status: string;
  workflow_state: string | null;
  refinement: "accepted" | "available" | "limit";
};

export type ComparisonSide = {
  asset: ApiAsset;
  provider: string | null;
  model_id: string | null;
  latency_ms: number | null;
  cost_usd: number | null;
  cost_source: string | null;
  evaluation: ApiEvaluation | null;
  feedback: {
    id: string;
    rating: number;
    selected: boolean;
    comment: string;
  } | null;
};

export function fetchEvaluation(assetId: string) {
  return request<ApiEvaluation>(`/v1/assets/${assetId}/evaluation`);
}

export function sendFeedback(
  assetId: string,
  body: { rating: number; selected: boolean; comment: string },
) {
  return request<ApiFeedback>(`/v1/assets/${assetId}/feedback`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function compareAssets(assetIds: string[]) {
  return request<{ campaign_id: string; heuristic: boolean; sides: ComparisonSide[] }>(
    "/v1/comparisons",
    {
      method: "POST",
      body: JSON.stringify({ asset_ids: assetIds }),
    },
  );
}

export type Layer = {
  name: string;
  visible: boolean;
  color: string | null;
  texture: "original" | "linen" | "brushed";
};

export type LayerDocument = {
  asset: ApiAsset;
  layers: Layer[];
  source_asset_id: string | null;
  can_decompose: boolean;
};

export function fetchLayers(id: string, signal: AbortSignal) {
  return request<LayerDocument>(`/v1/assets/${encodeURIComponent(id)}/layers`, { signal });
}

function styleBody(layers: Layer[]) {
  return JSON.stringify({ styles: layers.map(({ visible, color, texture }) => ({ visible, color, texture })) });
}

export async function previewLayers(id: string, layers: Layer[], solo: number | null, signal: AbortSignal) {
  const query = solo == null ? "" : `?solo=${solo}`;
  const response = await requestResponse(`/v1/assets/${id}/layer-preview${query}`, {
    method: "POST", body: styleBody(layers), signal,
  });
  return response.blob();
}

export function saveLayerVariant(id: string, layers: Layer[]) {
  return request<ApiAsset>(`/v1/assets/${id}/variants`, { method: "POST", body: styleBody(layers) });
}

export function cutProduct(id: string, points: number[][]) {
  return request<ApiAsset>(`/v1/assets/${id}/cutout`, { method: "POST", body: JSON.stringify({ points }) });
}

export function decomposeImage(id: string, key: string) {
  return request<ApiJob>(`/v1/assets/${id}/decompose`, {
    method: "POST", headers: { "Idempotency-Key": key },
  });
}
