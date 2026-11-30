import type { MetricSource } from "@/lib/types";

export function Metric({
  label,
  value,
  source,
}: {
  label: string;
  value: string;
  source: MetricSource;
}) {
  return (
    <div className="border-t border-line pt-3">
      <p className="text-xs text-ink-muted">{label}</p>
      <p className="mt-2 font-display text-3xl tracking-tight text-ink">{value}</p>
      <p className="mt-2 text-xs tracking-[0.12em] text-bronze uppercase">
        {source}
      </p>
    </div>
  );
}
