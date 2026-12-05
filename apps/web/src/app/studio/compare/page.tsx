import { Suspense } from "react";
import type { Metadata } from "next";
import { ComparePreview } from "@/components/studio/compare-preview";
import { Skeleton } from "@/components/studio/skeleton";

export const metadata: Metadata = {
  title: "Compare",
};

export default function ComparePage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-6">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-10 w-72" />
          <Skeleton className="h-80 w-full" />
        </div>
      }
    >
      <ComparePreview />
    </Suspense>
  );
}
