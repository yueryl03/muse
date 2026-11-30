import type { Metadata } from "next";
import { MonitoringPreview } from "@/components/studio/monitoring-preview";

export const metadata: Metadata = {
  title: "Monitoring",
};

export default function MonitoringPage() {
  return <MonitoringPreview />;
}
