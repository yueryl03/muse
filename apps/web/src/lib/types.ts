export type MetricSource = "Recorded" | "Estimated" | "Simulated";

export type CampaignStatus =
  | "draft"
  | "planning"
  | "awaiting_approval"
  | "ready"
  | "generating"
  | "review"
  | "delivered"
  | "failed"
  | "cancelled";

export type StyleId =
  | "luxury-editorial"
  | "minimalist"
  | "cinematic"
  | "lifestyle"
  | "product-photography"
  | "social-advertising";

export type AspectRatio = "1:1" | "4:5" | "3:4" | "16:9" | "9:16";

export type OutputFormat = "still" | "image-set" | "short-video";

export type StillId =
  | "atelier"
  | "hale"
  | "northline"
  | "lumen"
  | "field"
  | "sunday";

export type PlanStatus = "draft" | "pending_approval" | "approved";

export type GenerationPrompt = {
  provider: string;
  modelId: string;
  positivePrompt: string;
  negativePrompt: string;
};

export type ModelRecommendation = {
  provider: string;
  modelId: string;
  reason: string;
};

export type CreativePlan = {
  id?: string;
  version?: number;
  origin: "sample" | "live";
  status: PlanStatus;
  concept: string;
  rationale: string;
  visualDirection: string;
  composition: string;
  lighting: string;
  palette: string[];
  prompts: GenerationPrompt[];
  recommendedModels: ModelRecommendation[];
};

export type SampleAsset = {
  id: string;
  still: StillId;
  title: string;
  modelId: string;
  ratio: AspectRatio;
  origin: "sample";
};

export type ActivityItem = {
  at: string;
  text: string;
};

export type Campaign = {
  id: string;
  name: string;
  status: CampaignStatus;
  productDescription: string;
  brandIdentity: string;
  targetAudience: string;
  marketingObjective: string;
  creativeStyle: StyleId;
  aspectRatio: AspectRatio;
  outputFormat: OutputFormat;
  budgetUsd: number;
  referenceNames: string[];
  updatedAt: string;
  assets: SampleAsset[];
  plan: CreativePlan;
  activity: ActivityItem[];
  revisionsUsed?: number;
  revisionsMax?: number;
};

export type CampaignDraft = Omit<
  Campaign,
  "id" | "status" | "updatedAt" | "assets" | "plan" | "activity"
>;
