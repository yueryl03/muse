import { styleById } from "@/lib/styles";
import type { CampaignDraft, CreativePlan } from "@/lib/types";

export function buildSamplePlan(brief: CampaignDraft): CreativePlan {
  const preset = styleById(brief.creativeStyle);
  const product = clause(brief.productDescription);
  const audience = clause(brief.targetAudience);
  const objective = clause(brief.marketingObjective);
  const brand = clause(brief.brandIdentity);
  const hasReferences = brief.referenceNames.length > 0;

  return {
    origin: "sample",
    status: "pending_approval",
    concept: `${brief.name} places the product in a ${preset.name.toLowerCase()} frame so the offer reads before the line of type.`,
    rationale: `The audience is ${audience}. The objective is ${objective}. Brand cues stay with ${brand}.`,
    visualDirection: `${preset.direction} Product: ${product}.`,
    composition: `Hold a ${brief.aspectRatio} frame. Set the product on the left third and leave the remaining field clear.`,
    lighting: preset.lighting,
    palette: preset.palette,
    recommendedModels: [
      {
        provider: "Ark",
        modelId: "dola-seedream-5-5-261028",
        reason: hasReferences
          ? "The brief includes reference images, and Seedream accepts them on the image generation endpoint."
          : "Seedream stays available when reference images are added later.",
      },
      {
        provider: "Black Forest Labs",
        modelId: "flux-2-pro",
        reason:
          "FLUX.2 pro is the default still model when the frame is led by the written prompt.",
      },
    ],
    prompts: [
      {
        provider: "Ark",
        modelId: "dola-seedream-5-5-261028",
        positivePrompt: `${preset.promptLead} faithful to the supplied product reference. ${product}. Brand: ${brand}. ${preset.direction} Aspect ratio ${brief.aspectRatio}.`,
        negativePrompt:
          "warped logo, extra products, distorted geometry, cluttered background",
      },
      {
        provider: "Black Forest Labs",
        modelId: "flux-2-pro",
        positivePrompt: `${preset.promptLead} ${product}. Keep materials and proportions faithful to the reference. ${preset.lighting} Aspect ratio ${brief.aspectRatio}.`,
        negativePrompt:
          "misshapen product, unreadable label, plastic sheen, crowded props",
      },
    ],
  };
}

function clause(value: string) {
  const trimmed = value.trim().replace(/[.]+$/, "");
  return trimmed || "unspecified";
}
