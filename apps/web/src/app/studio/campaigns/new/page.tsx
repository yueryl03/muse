import type { Metadata } from "next";
import { CampaignForm } from "@/components/studio/campaign-form";

export const metadata: Metadata = {
  title: "New campaign",
};

export default function NewCampaignPage() {
  return <CampaignForm />;
}
