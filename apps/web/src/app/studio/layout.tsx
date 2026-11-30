import type { Metadata } from "next";
import { Suspense, type ReactNode } from "react";
import { Shell } from "@/components/studio/shell";
import { Skeleton } from "@/components/studio/skeleton";
import { StudioProvider } from "@/lib/studio-store";

export const metadata: Metadata = {
  title: "Studio",
};

export default function StudioLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense
      fallback={
        <div className="min-h-full bg-canvas px-4 py-10">
          <Skeleton className="h-8 w-40" />
          <Skeleton className="mt-6 h-64 w-full" />
        </div>
      }
    >
      <StudioProvider>
        <Shell>{children}</Shell>
      </StudioProvider>
    </Suspense>
  );
}

