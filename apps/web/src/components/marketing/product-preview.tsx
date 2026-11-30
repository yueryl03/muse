import { SampleStill } from "@/components/samples/sample-still";

export function ProductPreview() {
  return (
    <div className="border border-line bg-elevated shadow-[0_28px_70px_-40px_rgba(30,26,22,0.55)]">
      <div className="flex items-center justify-between border-b border-line px-4 py-3 text-xs text-ink-muted">
        <span className="font-display text-sm text-ink">Muse</span>
        <span>Atelier No. 12</span>
      </div>
      <div className="grid md:grid-cols-5">
        <div className="relative md:col-span-3">
          <SampleStill id="atelier" className="aspect-[4/5] w-full" />
          <span className="absolute top-3 left-3 bg-canvas/90 px-2 py-1 text-[11px] tracking-[0.12em] text-ink uppercase">
            Sample
          </span>
        </div>
        <div className="flex flex-col gap-4 border-t border-line p-5 md:col-span-2 md:border-t-0 md:border-l">
          <p className="text-[11px] tracking-[0.16em] text-bronze uppercase">
            Sample direction
          </p>
          <p className="font-display text-2xl leading-tight tracking-tight text-ink">
            A quiet bottle, held like a magazine cover.
          </p>
          <p className="text-sm leading-6 text-ink-muted">
            Warm stone light. The glass stays faithful to the reference, and the
            right field is left open for the name.
          </p>
          <dl className="mt-auto space-y-2 text-xs text-ink-muted">
            <div className="flex justify-between gap-3 border-t border-line pt-2">
              <dt>Model</dt>
              <dd className="text-ink">Seedream 5.5</dd>
            </div>
            <div className="flex justify-between gap-3 border-t border-line pt-2">
              <dt>Ratio</dt>
              <dd className="text-ink">4:5</dd>
            </div>
            <div className="flex justify-between gap-3 border-t border-line pt-2">
              <dt>Origin</dt>
              <dd className="text-ink">Sample</dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  );
}
