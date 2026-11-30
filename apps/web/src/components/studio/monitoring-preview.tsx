import { PageHeader } from "@/components/studio/page-header";

const metrics = [
  "Generation success rate",
  "Failed generation jobs",
  "Average and percentile latency",
  "API expenditure",
  "Model usage",
  "Evaluation scores",
  "Retry counts",
  "Workflow execution status",
];

export function MonitoringPreview() {
  return (
    <div>
      <PageHeader
        eyebrow="Monitoring"
        title="Evaluation and monitoring"
        lede="Recorded metrics appear here after generation jobs are stored. This preview does not chart sample traffic."
      />
      <ul className="mt-8 max-w-xl">
        {metrics.map((metric) => (
          <li
            key={metric}
            className="flex items-baseline justify-between gap-6 border-t border-line py-3 text-sm"
          >
            <span>{metric}</span>
            <span className="text-ink-muted">No recorded jobs</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
