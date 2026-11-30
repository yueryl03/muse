import type { Metadata } from "next";
import { CreativeDirector } from "@/components/studio/creative-director";

export const metadata: Metadata = {
  title: "Creative direction",
};

export default function CampaignPage() {
  return <CreativeDirector />;
}
