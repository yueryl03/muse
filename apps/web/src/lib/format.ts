import type { CampaignStatus, OutputFormat, StyleId } from "@/lib/types";
import { styleById } from "@/lib/styles";

export const STATUS_LABEL: Record<CampaignStatus, string> = {
  draft: "Draft",
  planning: "Planning",
  awaiting_approval: "Awaiting approval",
  ready: "Ready",
  generating: "Generating",
  review: "In review",
  delivered: "Delivered",
  failed: "Failed",
  cancelled: "Cancelled",
};

export const FORMAT_LABEL: Record<OutputFormat, string> = {
  still: "Still image",
  "image-set": "Image set",
  "short-video": "Short video",
};

export function styleName(id: StyleId) {
  return styleById(id).name;
}

export function formatWhen(iso: string) {
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
  }).format(new Date(iso));
}

export function formatMoney(value: number) {
  return new Intl.NumberFormat("en", {
    style: "currency",
    currency: "USD",
  }).format(value);
}
