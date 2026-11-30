import type { Campaign } from "@/lib/types";

const seedream = "dola-seedream-5-5-261028";
const flux = "flux-2-pro";

export const sampleCampaigns: Campaign[] = [
  {
    id: "atelier-no-12",
    name: "Atelier No. 12",
    status: "awaiting_approval",
    productDescription:
      "A 50ml fluted glass perfume with a matte charcoal cap and a cream letterpress label.",
    brandIdentity: "Warm stone, unlacquered brass, and a serif wordmark.",
    targetAudience: "Department store beauty buyers and the brand's existing clients.",
    marketingObjective: "Launch the extrait concentration with a print and paid social set.",
    creativeStyle: "luxury-editorial",
    aspectRatio: "4:5",
    outputFormat: "image-set",
    budgetUsd: 40,
    referenceNames: ["bottle-front.png", "cap-detail.png"],
    updatedAt: "2026-11-28T09:00:00.000Z",
    assets: [
      {
        id: "atelier-still",
        still: "atelier",
        title: "Cover study",
        modelId: seedream,
        ratio: "4:5",
        origin: "sample",
      },
    ],
    plan: {
      origin: "sample",
      status: "pending_approval",
      concept:
        "Treat the bottle as a magazine cover: one object, a stone ground, and enough quiet for the name.",
      rationale:
        "The extrait needs to feel rarer than the eau de parfum already in market. A crowded lifestyle scene would pull attention off the glass.",
      visualDirection:
        "Editorial still life. Fluted glass, matte charcoal cap, cream label. Warm stone and a hint of brass. No flowers.",
      composition:
        "4:5 frame. Bottle on the left third, cap fully visible, label square to camera. The right field stays empty for the collection name.",
      lighting:
        "Soft north light with a warm rim along the right edge of the glass so the fluting reads.",
      palette: ["#F3EEE6", "#1E1A16", "#7A5C45", "#C4A484"],
      recommendedModels: [
        {
          provider: "Ark",
          modelId: seedream,
          reason:
            "Reference images of the bottle and cap are available, and Seedream accepts reference images.",
        },
        {
          provider: "Black Forest Labs",
          modelId: flux,
          reason: "A second still model gives the team a comparison on the same brief.",
        },
      ],
      prompts: [
        {
          provider: "Ark",
          modelId: seedream,
          positivePrompt:
            "Luxury editorial photograph of a 50ml fluted glass perfume, matte charcoal cap, cream letterpress label, faithful to the reference images. Warm stone ground, hint of unlacquered brass, generous empty field on the right. Soft north light, warm rim on the glass. Aspect ratio 4:5.",
          negativePrompt:
            "flowers, extra bottles, warped label, glossy cap, cluttered tabletop",
        },
        {
          provider: "Black Forest Labs",
          modelId: flux,
          positivePrompt:
            "Luxury editorial product photograph, fluted perfume bottle with a matte charcoal cap and cream label. Stone ground, brass accent, empty field for type. Soft north light and a warm rim. Keep the bottle geometry faithful to the reference. Aspect ratio 4:5.",
          negativePrompt:
            "misshapen glass, unreadable label, plastic highlights, crowded props",
        },
      ],
    },
    activity: [
      {
        at: "2026-11-28T09:00:00.000Z",
        text: "Sample creative direction is waiting for approval.",
      },
      {
        at: "2026-11-27T15:20:00.000Z",
        text: "Brief filed with two reference photographs.",
      },
    ],
  },
  {
    id: "hale-stoneware",
    name: "Hale stoneware",
    status: "delivered",
    productDescription:
      "A low pouring bowl in speckled oatmeal clay with a raw foot.",
    brandIdentity: "Quiet utility. No logo on the vessel. Paper band only.",
    targetAudience: "Design-led home shops and their mailing list.",
    marketingObjective: "Announce the autumn firing to the wholesale list.",
    creativeStyle: "minimalist",
    aspectRatio: "1:1",
    outputFormat: "still",
    budgetUsd: 18,
    referenceNames: ["bowl-overhead.png"],
    updatedAt: "2026-11-21T11:00:00.000Z",
    assets: [
      {
        id: "hale-still",
        still: "hale",
        title: "Autumn firing",
        modelId: flux,
        ratio: "1:1",
        origin: "sample",
      },
      {
        id: "sunday-still",
        still: "sunday",
        title: "Morning table",
        modelId: seedream,
        ratio: "4:5",
        origin: "sample",
      },
    ],
    plan: {
      origin: "sample",
      status: "approved",
      concept: "One bowl, an open ground, and the clay doing the talking.",
      rationale:
        "Wholesale buyers need the profile and the speckle. A styled room would hide the foot.",
      visualDirection:
        "Minimalist catalogue frame. Oatmeal clay, raw foot, seamless warm ground.",
      composition: "Square frame. Bowl centred, foot visible, no props.",
      lighting: "Even light with a faint contact shadow.",
      palette: ["#F7F4EF", "#E7E1D8", "#1E1A16", "#8A8178"],
      recommendedModels: [
        {
          provider: "Black Forest Labs",
          modelId: flux,
          reason: "The frame is prompt-led and the object is simple.",
        },
      ],
      prompts: [
        {
          provider: "Black Forest Labs",
          modelId: flux,
          positivePrompt:
            "Minimalist product photograph of a low speckled oatmeal stoneware pouring bowl, raw foot visible, seamless warm ground, faint contact shadow. No logo. Square frame.",
          negativePrompt: "glossy glaze, pattern, hands, flowers, warped rim",
        },
      ],
    },
    activity: [
      {
        at: "2026-11-21T11:00:00.000Z",
        text: "Sample stills filed on the campaign. Simulated spend $6.40.",
      },
    ],
  },
  {
    id: "northline-field",
    name: "Northline Field",
    status: "review",
    productDescription:
      "A 38mm field watch with a black dial, bronze hands, and a leather strap.",
    brandIdentity: "Instrument maker. Navy, bronze, and plain type.",
    targetAudience: "Men and women who buy tools they intend to keep.",
    marketingObjective: "Support a short film and a homepage hero.",
    creativeStyle: "cinematic",
    aspectRatio: "16:9",
    outputFormat: "short-video",
    budgetUsd: 80,
    referenceNames: ["dial.png", "case-side.png"],
    updatedAt: "2026-11-26T18:30:00.000Z",
    assets: [
      {
        id: "northline-still",
        still: "northline",
        title: "Dial study",
        modelId: seedream,
        ratio: "16:9",
        origin: "sample",
      },
    ],
    plan: {
      origin: "sample",
      status: "approved",
      concept:
        "The watch as an instrument on a dark bench, ready to move into a six-second push-in.",
      rationale:
        "The film needs a still that can survive as a first frame. The dial must stay legible.",
      visualDirection:
        "Cinematic low key. Black dial, bronze hands, leather strap falling out of the pool of light.",
      composition:
        "16:9. Dial on the right third. Space on the left for a later title.",
      lighting: "One practical pool of light, falloff into charcoal.",
      palette: ["#141210", "#3A342E", "#C4A484", "#F3EEE6"],
      recommendedModels: [
        {
          provider: "Ark",
          modelId: seedream,
          reason: "Dial and case references need to hold through the still.",
        },
      ],
      prompts: [
        {
          provider: "Ark",
          modelId: seedream,
          positivePrompt:
            "Cinematic product still of a 38mm field watch, black dial, bronze hands, leather strap, faithful to the reference. Dark bench, one practical light, 16:9, empty field on the left.",
          negativePrompt:
            "extra watches, chrome sports case, unreadable indices, neon grade",
        },
      ],
    },
    activity: [
      {
        at: "2026-11-26T18:30:00.000Z",
        text: "Sample still is in review before a video brief.",
      },
    ],
  },
  {
    id: "lumen-serum",
    name: "Lumen serum",
    status: "draft",
    productDescription:
      "A 30ml frosted glass dropper of pale green serum with a white collar.",
    brandIdentity: "Clinical calm. Ivory, sage, and a small sans wordmark.",
    targetAudience: "Skincare shoppers comparing textures on a product page.",
    marketingObjective: "Replace the current pack shot on the product page.",
    creativeStyle: "product-photography",
    aspectRatio: "1:1",
    outputFormat: "still",
    budgetUsd: 12,
    referenceNames: ["serum-front.png"],
    updatedAt: "2026-11-29T08:10:00.000Z",
    assets: [
      {
        id: "lumen-still",
        still: "lumen",
        title: "Pack study",
        modelId: flux,
        ratio: "1:1",
        origin: "sample",
      },
      {
        id: "field-still",
        still: "field",
        title: "Social crop",
        modelId: seedream,
        ratio: "4:5",
        origin: "sample",
      },
    ],
    plan: {
      origin: "sample",
      status: "draft",
      concept: "A clear pack shot the page can crop without losing the dropper.",
      rationale:
        "The current photograph clips the bulb. The replacement has to show the full object and the sage liquid.",
      visualDirection:
        "Seamless ivory ground, frosted glass, pale sage liquid, white collar.",
      composition: "Square. Bottle vertical and fully in frame, including the bulb.",
      lighting: "Large soft source, neutral, faint contact shadow.",
      palette: ["#F6F3EE", "#FFFFFF", "#C9D5CC", "#1E1A16"],
      recommendedModels: [
        {
          provider: "Black Forest Labs",
          modelId: flux,
          reason: "Catalogue clarity is the requirement, and the brief is a single object.",
        },
      ],
      prompts: [
        {
          provider: "Black Forest Labs",
          modelId: flux,
          positivePrompt:
            "Studio product photograph of a 30ml frosted glass dropper bottle, pale sage serum, white collar, full bulb in frame, seamless ivory ground, neutral soft light. Square.",
          negativePrompt: "cropped bulb, coloured gel light, water droplets, extra bottles",
        },
      ],
    },
    activity: [
      {
        at: "2026-11-29T08:10:00.000Z",
        text: "Draft brief opened. The sample direction is still being edited.",
      },
    ],
  },
];

export const simulatedUsage = [
  { model: "Seedream", jobs: 18 },
  { model: "FLUX.2 pro", jobs: 11 },
  { model: "Seedance", jobs: 4 },
];
