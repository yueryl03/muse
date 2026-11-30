import type { StyleId } from "@/lib/types";

export type StylePreset = {
  id: StyleId;
  name: string;
  description: string;
  direction: string;
  lighting: string;
  palette: string[];
  promptLead: string;
};

export const STYLE_PRESETS: StylePreset[] = [
  {
    id: "luxury-editorial",
    name: "Luxury editorial",
    description: "Magazine crop, quiet metal, and room around the object.",
    direction:
      "Editorial still life with stone, warm metal, and a generous empty field.",
    lighting: "Soft north light with one warm edge along the glass or metal.",
    palette: ["#F3EEE6", "#1E1A16", "#7A5C45", "#C4A484"],
    promptLead: "Luxury editorial photograph,",
  },
  {
    id: "minimalist",
    name: "Minimalist",
    description: "One object, an open ground, and almost no props.",
    direction: "A single product on a seamless warm ground, centred and quiet.",
    lighting: "Even, shadowless light with a faint contact shadow.",
    palette: ["#F7F4EF", "#E7E1D8", "#1E1A16", "#8A8178"],
    promptLead: "Minimalist product photograph,",
  },
  {
    id: "cinematic",
    name: "Cinematic",
    description: "Low key grade and a single practical light.",
    direction: "Wide, low-key frame with a practical highlight and deep shadow.",
    lighting: "One hard practical source, falloff into charcoal.",
    palette: ["#141210", "#3A342E", "#C4A484", "#F3EEE6"],
    promptLead: "Cinematic product still,",
  },
  {
    id: "lifestyle",
    name: "Lifestyle",
    description: "The product in a lived-in room, hands left out of frame.",
    direction:
      "A morning interior, linen and wood, the product used rather than posed.",
    lighting: "Window light from the left, soft and slightly warm.",
    palette: ["#E9D7C3", "#F7F1E8", "#6B625A", "#3E5344"],
    promptLead: "Lifestyle photograph,",
  },
  {
    id: "product-photography",
    name: "Product photography",
    description: "Seamless ground, accurate colour, catalogue clarity.",
    direction:
      "Catalogue frame on a seamless ground, geometry faithful to the reference.",
    lighting: "Large soft source above and slightly in front, neutral colour.",
    palette: ["#F6F3EE", "#FFFFFF", "#D5D0C8", "#1E1A16"],
    promptLead: "Studio product photograph,",
  },
  {
    id: "social-advertising",
    name: "Social media advertising",
    description: "Tight crop and a clear field for a short line of type.",
    direction:
      "Tight vertical crop with the product large and a quiet band for type.",
    lighting: "Clean key light, higher contrast, fast to read at thumb size.",
    palette: ["#E7DDD2", "#1E1A16", "#7A5C45", "#F3EEE6"],
    promptLead: "Social advertising still,",
  },
];

export function styleById(id: StyleId) {
  return STYLE_PRESETS.find((preset) => preset.id === id) ?? STYLE_PRESETS[0];
}
