"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AssetFrame } from "@/components/studio/asset-frame";
import { primaryClass, secondaryClass } from "@/components/studio/buttons";
import { AreaField, ChoiceField } from "@/components/studio/fields";
import { PageHeader } from "@/components/studio/page-header";
import { ScoreTable } from "@/components/studio/score-table";
import { Skeleton } from "@/components/studio/skeleton";
import {
  ApiError,
  assetFileUrl,
  cancelJob,
  createGeneration,
  fetchAssets,
  fetchEvaluation,
  fetchJob,
  fetchJobs,
  sendFeedback,
  type ApiAsset,
  type ApiEvaluation,
  type ApiJob,
} from "@/lib/api";
import { useStudio } from "@/lib/studio-store";
import type { Campaign, CampaignStatus } from "@/lib/types";

const openStatuses = new Set(["queued", "running"]);
const startable = new Set<CampaignStatus>([
  "ready",
  "review",
  "delivered",
  "generating",
  "failed",
]);

const statusCopy: Record<string, string> = {
  queued: "Queued. The image has not started yet.",
  running: "Generating. The file is saved only after the provider returns it.",
  succeeded: "Saved.",
  failed: "The image was not saved.",
  timed_out: "The provider timed out. No sample was substituted.",
  cancelled: "Cancelled before a file was saved.",
};

export function GenerationPreview() {
  const params = useSearchParams();
  const requested = params.get("campaign") ?? "";
  const router = useRouter();
  const { campaigns, ready } = useStudio();
  const eligible = campaigns.filter(
    (campaign) => campaign.plan.status === "approved" && startable.has(campaign.status),
  );
  const selected = campaigns.find((campaign) => campaign.id === requested) ?? eligible[0] ?? null;
  if (!ready) return <Skeleton className="h-80 w-full" />;
  return <CampaignGeneration key={selected?.id ?? ""} selected={selected} eligible={eligible}
    onSelect={(id) => router.replace(`/studio/generation?campaign=${encodeURIComponent(id)}`, { scroll: false })} />;
}

function CampaignGeneration({ selected, eligible, onSelect }: {
  selected: Campaign | null;
  eligible: Campaign[];
  onSelect: (id: string) => void;
}) {
  const { persisted, reload } = useStudio();
  const [draft, setPrompt] = useState<string | null>(null);
  const prompt = draft ?? selected?.plan.prompts[0]?.positivePrompt ?? "";
  const campaignId = selected?.id;
  const [job, setJob] = useState<ApiJob | null>(null);
  const [assets, setAssets] = useState<ApiAsset[]>([]);
  const [evaluation, setEvaluation] = useState<ApiEvaluation | null>(null);
  const [rating, setRating] = useState("4");
  const [comment, setComment] = useState("");
  const [reviewNote, setReviewNote] = useState("");
  const [mode, setMode] = useState<"demo" | "live" | "unknown">("unknown");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    const controller = new AbortController();
    fetch(`${base}/v1/mode`, { signal: controller.signal })
      .then((response) => (response.ok ? response.json() : Promise.reject()))
      .then((body: { mode?: string }) => {
        setMode(body.mode === "live" ? "live" : "demo");
      })
      .catch(() => setMode("unknown"));
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!campaignId || !persisted) return;
    let cancel = false;
    Promise.all([fetchJobs(campaignId), fetchAssets(campaignId)])
      .then(([jobs, rows]) => {
        if (cancel) return;
        setJob(jobs[0] ?? null);
        setAssets(rows.filter((row) => row.kind === "image"));
        setEvaluation(null);
        setReviewNote("");
        setError("");
      })
      .catch((cause) => {
        if (!cancel) setError(cause instanceof ApiError ? cause.message : "Jobs could not be loaded.");
      });
    return () => {
      cancel = true;
    };
  }, [campaignId, persisted]);

  useEffect(() => {
    if (!job || !openStatuses.has(job.status)) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    const jobId = job.id;
    async function poll() {
      try {
        const next = await fetchJob(jobId);
        if (stopped) return;
        if (openStatuses.has(next.status)) {
          if (next.status !== job?.status) setJob(next);
          timer = setTimeout(poll, 1500);
          return;
        }
        const rows = await fetchAssets(next.campaign_id);
        if (stopped) return;
        setAssets(rows.filter((row) => row.kind === "image"));
        setJob(next);
        setError("");
        void reload().catch(() => undefined);
      } catch (cause) {
        if (!stopped) {
          setError(cause instanceof ApiError ? cause.message : "Reconnecting to the job…");
          timer = setTimeout(poll, 3000);
        }
      }
    }
    timer = setTimeout(poll, 1500);
    return () => { stopped = true; clearTimeout(timer); };
  }, [job, reload]);

  async function start() {
    if (!selected || !prompt.trim()) return;
    const first = selected.plan.prompts[0];
    setBusy(true);
    setError("");
    try {
      const created = await createGeneration(
        {
          campaign_id: selected.id,
          provider: first?.provider || "OpenRouter",
          model_id: first?.modelId || "bytedance-seed/seedream-5-5",
          modality: "image",
          prompt_snapshot: prompt.trim(),
        },
        crypto.randomUUID(),
      );
      setJob(created);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The image could not be started.");
    } finally {
      setBusy(false);
    }
  }

  async function cancel() {
    if (!job) return;
    setBusy(true);
    setError("");
    try {
      setJob(await cancelJob(job.id));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The job could not be cancelled.");
    } finally {
      setBusy(false);
    }
  }

  const latest = assets[0];
  const latestId = latest?.id;

  useEffect(() => {
    if (!latestId) return;
    let cancel = false;
    fetchEvaluation(latestId)
      .then((row) => {
        if (!cancel) setEvaluation(row);
      })
      .catch(() => {
        if (!cancel) setEvaluation(null);
      });
    return () => {
      cancel = true;
    };
  }, [latestId]);

  async function review(selected: boolean) {
    if (!latest) return;
    const value = Number(rating);
    if (!Number.isInteger(value) || value < 1 || value > 5) {
      setError("Rate the image from 1 to 5.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const saved = await sendFeedback(latest.id, {
        rating: value,
        selected,
        comment: comment.trim(),
      });
      setReviewNote(
        saved.refinement === "accepted"
          ? "Selected. The campaign is delivered."
          : saved.refinement === "available"
            ? "Changes requested. Edit the prompt and generate again. A weak score does not start another image."
            : "This direction has already been revised twice. The image stays in review.",
      );
      await reload();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The review could not be saved.");
    } finally {
      setBusy(false);
    }
  }

  const running = job != null && openStatuses.has(job.status);
  const approved = selected?.plan.status === "approved" && selected != null && startable.has(selected.status);
  const lede =
    mode === "live"
      ? "Seedream stills run through OpenRouter after you start a job. A saved image then receives heuristic scores. Approval does not start generation."
      : "Demo mode draws a labelled sample and sample scores. Approval does not start generation.";


  return (
    <div>
      <PageHeader eyebrow="Generation" title="Image studio" lede={lede} />
      {!persisted ? (
        <p className="mt-8 text-sm leading-6 text-ink-muted">
          This browser is keeping the brief locally. Image generation runs when the studio API is reachable.
        </p>
      ) : (
        <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1.2fr)_minmax(260px,0.6fr)]">
          <div className="space-y-6">
            {latest ? (
              <AssetFrame
                editId={latest.id}
                src={assetFileUrl(latest.id)}
                title={selected?.name ?? "Generated still"}
                meta={`${latest.width ?? "—"}×${latest.height ?? "—"}`}
                origin={latest.origin === "live" ? "live" : "sample"}
              />
            ) : (
              <div className="flex aspect-[4/5] items-center justify-center border border-line bg-bronze-soft px-6 text-center text-sm leading-6 text-ink-muted">
                No image is stored for this campaign yet.
              </div>
            )}
            {assets.length > 1 ? (
              <ul className="grid grid-cols-3 gap-3">
                {assets.slice(1, 4).map((asset) => (
                  <li key={asset.id}>
                    <AssetFrame
                      editId={asset.id}
                      src={assetFileUrl(asset.id)}
                      title="Earlier still"
                      meta={asset.origin === "live" ? "Live" : "Sample"}
                      origin={asset.origin === "live" ? "live" : "sample"}
                    />
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
          <div className="space-y-5">
            <ChoiceField
              label="Campaign"
              value={selected?.id ?? ""}
              onChange={onSelect}
              options={
                eligible.length
                  ? eligible.map((campaign) => ({ value: campaign.id, label: campaign.name }))
                  : [{ value: "", label: "No approved campaign" }]
              }
            />
            <AreaField
              label="Generation prompt"
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
            />
            <p className="text-xs leading-5 text-ink-muted">
              The negative prompt stays on the plan. This call sends the generation prompt only.
            </p>
            <div className="space-y-2">
              <p className="text-xs tracking-[0.14em] text-bronze uppercase">Generation progress</p>
              <div className="h-1 bg-line">
                <div
                  className={`h-full bg-bronze ${running ? "w-2/3 animate-pulse" : job?.status === "succeeded" ? "w-full" : "w-1/4"}`}
                />
              </div>
              <p className="text-sm leading-6 text-ink">
                {job ? (statusCopy[job.status] ?? job.status) : "No job is running."}
                {job?.status === "succeeded" && selected ? (
                  <>
                    {" "}
                    <Link
                      href={`/studio/campaigns/${selected.id}`}
                      className="text-bronze underline underline-offset-4"
                    >
                      View {selected.name}
                    </Link>
                    .
                  </>
                ) : null}
              </p>
              {job?.error_message ? (
                <p className="text-sm leading-6 text-ink-muted">{job.error_message}</p>
              ) : null}
              {job ? (
                <p className="text-xs leading-5 text-ink-muted">
                  {job.provider} · {job.model_id}
                  {job.cost_source ? ` · ${job.cost_source}` : ""}
                </p>
              ) : null}
            </div>
            {latest ? (
              <div className="space-y-3 border-t border-line pt-5">
                <p className="text-xs tracking-[0.14em] text-bronze uppercase">Heuristic scores</p>
                <ScoreTable scores={evaluation?.scores ?? null} mean={evaluation?.mean} />
                <p className="text-sm leading-6 text-ink-muted">
                  {evaluation
                    ? evaluation.evaluator_model === "sample"
                      ? "Sample scores. No vision model was called. These are not a measured review."
                      : "Heuristic scores from the vision model. These are judgements, not a measured review."
                    : "No heuristic score was recorded for this image."}
                </p>
                {evaluation && !evaluation.passed ? (
                  <p className="text-sm leading-6 text-ink">
                    The mean is below 0.70. The prompt can be revised, and another image starts only when you generate again.
                  </p>
                ) : null}
                {evaluation?.rationale ? (
                  <p className="text-sm leading-6 text-ink">{evaluation.rationale}</p>
                ) : null}
                <AreaField
                  label="Review note"
                  value={comment}
                  onChange={(event) => setComment(event.target.value)}
                />
                <label className="flex flex-col gap-2 text-sm text-ink">
                  Rating
                  <input
                    type="number"
                    min={1}
                    max={5}
                    value={rating}
                    onChange={(event) => setRating(event.target.value)}
                    className="h-10 w-24 rounded-sm border border-line bg-elevated px-3"
                  />
                </label>
                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    className={primaryClass()}
                    disabled={busy}
                    onClick={() => review(true)}
                  >
                    Select this output
                  </button>
                  <button
                    type="button"
                    className={secondaryClass()}
                    disabled={busy}
                    onClick={() => review(false)}
                  >
                    Request changes
                  </button>
                </div>
                {reviewNote ? <p className="text-sm leading-6 text-ink">{reviewNote}</p> : null}
                {assets.length > 1 ? (
                  <Link
                    href={`/studio/compare?campaign=${selected?.id ?? ""}`}
                    className="text-sm text-bronze underline underline-offset-4"
                  >
                    Compare recorded stills
                  </Link>
                ) : null}
              </div>
            ) : null}
            {error ? <p className="text-sm leading-6 text-ink">{error}</p> : null}
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                className={primaryClass()}
                disabled={!approved || busy || running || !prompt.trim()}
                onClick={start}
              >
                Generate image
              </button>
              {running ? (
                <button type="button" className={secondaryClass()} disabled={busy} onClick={cancel}>
                  Cancel
                </button>
              ) : null}
            </div>
            {!approved ? (
              <p className="text-sm leading-6 text-ink-muted">
                Approve the creative plan before generating an image. Approval does not start the job.
              </p>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
