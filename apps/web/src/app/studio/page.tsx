import type { Metadata } from "next";
import { DashboardView } from "@/components/studio/dashboard-view";

export const metadata: Metadata = {
  title: "Studio",
};

export default function StudioPage() {
  return <DashboardView />;
}
