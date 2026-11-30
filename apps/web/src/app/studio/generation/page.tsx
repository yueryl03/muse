import type { Metadata } from "next";
import { GenerationPreview } from "@/components/studio/generation-preview";

export const metadata: Metadata = {
  title: "Generation",
};

export default function GenerationPage() {
  return <GenerationPreview />;
}
