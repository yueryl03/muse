import { SampleStill } from "@/components/samples/sample-still";
import type { StillId } from "@/lib/types";

export function AssetFrame({
  still,
  src,
  title,
  meta,
  ratio = "4 / 5",
  origin = "sample",
}: {
  still?: StillId;
  src?: string;
  title: string;
  meta: string;
  ratio?: string;
  origin?: "sample" | "live";
}) {
  return (
    <figure>
      <div
        className="relative overflow-hidden border border-line bg-bronze-soft"
        style={{ aspectRatio: ratio }}
      >
        {src ? (
          <img src={src} alt={title} className="h-full w-full object-cover" />
        ) : still ? (
          <SampleStill id={still} className="h-full w-full" />
        ) : null}
        <span className="absolute top-3 left-3 bg-canvas/90 px-2 py-1 text-[11px] tracking-[0.12em] text-ink uppercase">
          {origin === "live" ? "Live" : "Sample"}
        </span>
      </div>
      <figcaption className="mt-3 flex items-baseline justify-between gap-3 text-sm">
        <span className="text-ink">{title}</span>
        <span className="text-right text-ink-muted">{meta}</span>
      </figcaption>
    </figure>
  );
}
