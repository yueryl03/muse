import { SampleStill } from "@/components/samples/sample-still";
import type { StillId } from "@/lib/types";

export function AssetFrame({
  still,
  title,
  meta,
  ratio = "4 / 5",
}: {
  still: StillId;
  title: string;
  meta: string;
  ratio?: string;
}) {
  return (
    <figure>
      <div
        className="relative overflow-hidden border border-line bg-bronze-soft"
        style={{ aspectRatio: ratio }}
      >
        <SampleStill id={still} className="h-full w-full" />
        <span className="absolute top-3 left-3 bg-canvas/90 px-2 py-1 text-[11px] tracking-[0.12em] text-ink uppercase">
          Sample
        </span>
      </div>
      <figcaption className="mt-3 flex items-baseline justify-between gap-3 text-sm">
        <span className="text-ink">{title}</span>
        <span className="text-right text-ink-muted">{meta}</span>
      </figcaption>
    </figure>
  );
}
