import type { HeuristicScores } from "@/lib/api";

export const scoreRows: { key: keyof HeuristicScores; label: string }[] = [
  { key: "prompt_adherence", label: "Prompt adherence" },
  { key: "product_fidelity", label: "Product fidelity" },
  { key: "brand_consistency", label: "Brand consistency" },
  { key: "composition", label: "Composition" },
  { key: "aesthetic_quality", label: "Aesthetic quality" },
  { key: "channel_suitability", label: "Channel suitability" },
];

export function formatScore(value: number | null | undefined) {
  if (value == null || Number.isNaN(value)) return "Not recorded";
  return value.toFixed(2);
}

export function ScoreTable({
  scores,
  mean,
}: {
  scores: HeuristicScores | null;
  mean?: number | null;
}) {
  return (
    <table className="w-full text-left text-sm">
      <caption className="sr-only">Heuristic scores</caption>
      <tbody>
        {scoreRows.map((row) => (
          <tr key={row.key} className="border-b border-line">
            <th className="py-2 font-normal text-ink">{row.label}</th>
            <td className="py-2 text-right text-ink-muted">
              {formatScore(scores ? scores[row.key] : null)}
            </td>
          </tr>
        ))}
        <tr>
          <th className="py-2 font-normal text-ink">Mean</th>
          <td className="py-2 text-right text-ink-muted">{formatScore(mean)}</td>
        </tr>
      </tbody>
    </table>
  );
}
