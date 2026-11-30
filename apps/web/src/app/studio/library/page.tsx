import type { Metadata } from "next";
import { LibraryPreview } from "@/components/studio/library-preview";

export const metadata: Metadata = {
  title: "Library",
};

export default function LibraryPage() {
  return <LibraryPreview />;
}
