import type { Metadata } from "next";
import { VideoPreview } from "@/components/studio/video-preview";

export const metadata: Metadata = {
  title: "Video",
};

export default function VideoPage() {
  return <VideoPreview />;
}
