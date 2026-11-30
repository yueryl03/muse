"use client";

import { AssetFrame } from "@/components/studio/asset-frame";
import { PageHeader } from "@/components/studio/page-header";
import { secondaryClass } from "@/components/studio/buttons";

const rows = [
  "Latency",
  "API cost",
  "Prompt adherence",
  "Product fidelity",
  "Visual quality",
  "Evaluation rationale",
];

export function ComparePreview() {
  return (
    <div>
      <PageHeader
        eyebrow="Comparison"
        title="Model comparison"
        lede="Equivalent requests will sit side by side once both models have recorded a result. Nothing below is a measured score."
      />
      <div className="mt-8 grid gap-8 lg:grid-cols-2">
        <AssetFrame
          still="atelier"
          title="Seedream 5.5"
          meta="dola-seedream-5-5-261028 · Sample"
        />
        <AssetFrame
          still="lumen"
          title="FLUX.2 pro"
          meta="flux-2-pro · Sample"
        />
      </div>
      <table className="mt-8 w-full text-left text-sm">
        <caption className="sr-only">
          Comparison fields awaiting recorded results
        </caption>
        <thead>
          <tr className="border-b border-line text-ink-muted">
            <th className="py-3 font-medium">Field</th>
            <th className="py-3 font-medium">Seedream</th>
            <th className="py-3 font-medium">FLUX.2 pro</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row} className="border-b border-line">
              <th className="py-3 font-normal text-ink">{row}</th>
              <td className="py-3 text-ink-muted">Not recorded</td>
              <td className="py-3 text-ink-muted">Not recorded</td>
            </tr>
          ))}
        </tbody>
      </table>
      <button type="button" className={`${secondaryClass()} mt-6`} disabled>
        Select the best output
      </button>
      <p className="mt-3 text-sm text-ink-muted">
        Selection is available once both outputs are recorded generations.
      </p>
    </div>
  );
}
