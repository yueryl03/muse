import { STATUS_LABEL } from "@/lib/format";
import type { CampaignStatus } from "@/lib/types";
import { cn } from "cn";

const tone: Record<CampaignStatus, string> = {
  draft: "bg-ink-muted",
  planning: "bg-bronze",
  awaiting_approval: "bg-warning",
  ready: "bg-bronze",
  generating: "bg-bronze",
  review: "bg-warning",
  delivered: "bg-positive",
  failed: "bg-danger",
  cancelled: "bg-ink-muted",
};

export function StatusPill({ status }: { status: CampaignStatus }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm text-ink">
      <span className={cn("size-1.5 rounded-full", tone[status])} aria-hidden />
      {STATUS_LABEL[status]}
    </span>
  );
}
