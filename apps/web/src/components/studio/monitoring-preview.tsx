"use client";

import { useEffect, useState } from "react";
import { Metric } from "@/components/studio/metric";
import { PageHeader } from "@/components/studio/page-header";
import { Skeleton } from "@/components/studio/skeleton";
import { UsageChart } from "@/components/studio/usage-chart";

type Metrics = {
  jobs: number;
  succeeded: number;
  failed: number;
  timed_out: number;
  cancelled: number;
  running: number;
  success_rate: number | null;
  latency_ms_avg: number | null;
  latency_ms_p50: number | null;
  latency_ms_p95: number | null;
  spend_usd: number;
  simulated_jobs: number;
  retries: number;
  models: { model_id: string; jobs: number }[];
  evaluation_mean: number | null;
  workflows: Record<string, number>;
};

const emptyLabels = [
  "Generation success rate",
  "Failed generation jobs",
  "Average and percentile latency",
  "API expenditure",
  "Model usage",
  "Evaluation scores",
  "Retry counts",
  "Workflow execution status",
];

function percent(value: number | null) {
  if (value == null) return "No recorded jobs";
  return `${Math.round(value * 100)}%`;
}

function milliseconds(value: number | null) {
  if (value == null) return "No recorded jobs";
  return `${Math.round(value)} ms`;
}

export function MonitoringPreview() {
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [unreachable, setUnreachable] = useState(false);

  useEffect(() => {
    const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    const controller = new AbortController();
    fetch(`${base}/v1/metrics`, { signal: controller.signal })
      .then((response) => (response.ok ? response.json() : Promise.reject()))
      .then((body: Metrics) => setMetrics(body))
      .catch(() => setUnreachable(true));
    return () => controller.abort();
  }, []);

  if (!metrics && !unreachable) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-10 w-72" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  const recorded = metrics != null && metrics.jobs > 0;

  return (
    <div>
      <PageHeader
        eyebrow="Monitoring"
        title="Evaluation and monitoring"
        lede={
          recorded
            ? "Figures on this page are counted from stored jobs. A simulated job is labelled and is not added to live spend."
            : "Recorded metrics appear here after generation jobs are stored. This page does not chart sample traffic."
        }
      />
      {unreachable ? (
        <p className="mt-8 text-sm leading-6 text-ink-muted">
          The studio API is unreachable. Nothing below is a sample chart.
        </p>
      ) : null}
      {!recorded ? (
        <ul className="mt-8 max-w-xl">
          {emptyLabels.map((metric) => (
            <li
              key={metric}
              className="flex items-baseline justify-between gap-6 border-t border-line py-3 text-sm"
            >
              <span>{metric}</span>
              <span className="text-ink-muted">No recorded jobs</span>
            </li>
          ))}
        </ul>
      ) : metrics ? (
        <div className="mt-8 space-y-10">
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            <Metric label="Success rate" value={percent(metrics.success_rate)} source="Recorded" />
            <Metric label="Failed or timed out" value={String(metrics.failed + metrics.timed_out)} source="Recorded" />
            <Metric label="Average latency" value={milliseconds(metrics.latency_ms_avg)} source="Recorded" />
            <Metric label="Live spend" value={`$${metrics.spend_usd.toFixed(2)}`} source="Recorded" />
          </div>
          <p className="text-sm leading-6 text-ink-muted">
            {metrics.succeeded} succeeded, {metrics.failed} failed, {metrics.timed_out} timed out, {metrics.cancelled} cancelled, {metrics.running} still open.
            {" "}
            {metrics.retries} retried attempts.
            {metrics.simulated_jobs > 0 ? ` ${metrics.simulated_jobs} jobs are simulated.` : ""}
            {" "}
            p50 {milliseconds(metrics.latency_ms_p50)}, p95 {milliseconds(metrics.latency_ms_p95)}.
            {" "}
            Heuristic mean {metrics.evaluation_mean == null ? "is not recorded" : metrics.evaluation_mean.toFixed(2)}.
          </p>
          {metrics.models.length > 0 ? (
            <UsageChart
              data={metrics.models.map((model) => ({
                model: model.model_id,
                jobs: model.jobs,
              }))}
            />
          ) : null}
          <ul className="max-w-xl">
            {Object.entries(metrics.workflows).map(([state, count]) => (
              <li
                key={state}
                className="flex items-baseline justify-between gap-6 border-t border-line py-3 text-sm"
              >
                <span>{state}</span>
                <span className="text-ink-muted">{count}</span>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
