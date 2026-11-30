import type { Metadata } from "next";
import { ComparePreview } from "@/components/studio/compare-preview";

export const metadata: Metadata = {
  title: "Compare",
};

export default function ComparePage() {
  return <ComparePreview />;
}
