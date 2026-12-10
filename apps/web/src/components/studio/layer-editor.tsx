"use client";

import { useEffect, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Box, Check, Eye, EyeOff } from "lucide-react";
import { primaryClass, secondaryClass } from "@/components/studio/buttons";
import { LayerStackView } from "@/components/studio/layer-stack-view";
import { PageHeader } from "@/components/studio/page-header";
import { Skeleton } from "@/components/studio/skeleton";
import {
  ApiError,
  assetFileUrl,
  cutProduct,
  decomposeImage,
  fetchAssets,
  fetchJob,
  fetchLayers,
  previewLayers,
  saveLayerVariant,
  type Layer,
  type LayerDocument,
} from "@/lib/api";
import { useStudio } from "@/lib/studio-store";

const linkClass = "text-sm text-bronze underline underline-offset-4";
const swatches = ["#31514a", "#af664b", "#d6b893", "#c9d1e4", "#262626"];
const textures = {
  original: "Original",
  linen: "Linen",
  brushed: "Brushed",
} as const;
const viewModes = [
  { name: "Composite", slug: "" },
  { name: "3D layers", slug: "3d" },
  { name: "Selected layer", slug: "solo" },
  { name: "Saved image", slug: "saved" },
] as const;
type View = (typeof viewModes)[number]["name"];

export function LayerEditor({ assetId }: { assetId: string }) {
  const [doc, setDoc] = useState<LayerDocument | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchLayers(assetId, controller.signal)
      .then(setDoc)
      .catch((cause) => {
        if (!controller.signal.aborted)
          setError(cause.message || "The layers could not be loaded.");
      });
    return () => controller.abort();
  }, [assetId, attempt]);
  if (doc) return <Editor doc={doc} />;
  if (error)
    return (
      <div className="space-y-4">
        <p role="alert">{error}</p>
        <button
          className={secondaryClass()}
          onClick={() => {
            setError("");
            setAttempt(attempt + 1);
          }}
        >
          Retry
        </button>
        <Link className={linkClass + " ml-4"} href="/studio/library">
          Asset library
        </Link>
      </div>
    );
  return <Skeleton className="h-96 w-full" />;
}

function Editor({ doc }: { doc: LayerDocument }) {
  const router = useRouter();
  const params = useSearchParams();
  const jobId = params.get("job");
  const id = doc.asset.id;
  const path = `/studio/library/${id}`;
  const { campaigns } = useStudio();
  const campaign = campaigns.find((item) => item.id === doc.asset.campaign_id);
  const [layers, setLayers] = useState(doc.layers);
  const [selected, setSelected] = useState(doc.layers.length > 1 ? 1 : 0);
  const modes = viewModes.filter(
    (mode) => mode.slug !== "3d" || layers.length > 1,
  );
  const view =
    modes.find((mode) => mode.slug === params.get("view"))?.name ?? "Composite";
  const in3D = view === "3D layers";
  function setView(next: View) {
    const url = new URL(window.location.href);
    const slug = viewModes.find((mode) => mode.name === next)?.slug;
    if (slug) url.searchParams.set("view", slug);
    else url.searchParams.delete("view");
    window.history.replaceState(null, "", url);
  }
  const [cursor, setCursor] = useState([0.5, 0.5]);
  const [points, setPoints] = useState<number[][] | null>(null);
  const [preview, setPreview] = useState<{
    url: string;
    layers: Layer[];
    solo: number | null;
  } | null>(null);
  const [previewError, setPreviewError] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const requestKey = useRef<string | null>(null);
  const layer = layers[selected];
  const dirty = JSON.stringify(layers) !== JSON.stringify(doc.layers);
  const savedView =
    points !== null ||
    view === "Saved image" ||
    (view === "Composite" && !dirty);
  const solo = view === "Selected layer" ? selected : null;
  const locked = busy || Boolean(jobId);

  useEffect(() => {
    if (savedView || in3D) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const blob = await previewLayers(id, layers, solo, controller.signal);
        if (controller.signal.aborted) return;
        setPreview({ url: URL.createObjectURL(blob), layers, solo });
        setPreviewError("");
      } catch (cause) {
        if (!controller.signal.aborted)
          setPreviewError(
            cause instanceof Error ? cause.message : "Preview unavailable.",
          );
      }
    }, 110);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [id, layers, savedView, solo, in3D]);

  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview.url);
    },
    [preview],
  );

  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const job = await fetchJob(jobId!);
        if (cancelled) return;
        setError("");
        if (
          job.campaign_id !== doc.asset.campaign_id ||
          job.parameters.layer_source_id !== id
        )
          throw new Error("This job belongs to another image.");
        if (job.status === "succeeded") {
          const assets = await fetchAssets(job.campaign_id);
          if (cancelled) return;
          const version = assets.find((asset) => asset.job_id === job.id);
          if (!version)
            throw new Error("The separated image could not be found.");
          router.replace(`/studio/library/${version.id}`);
          return;
        }
        if (job.status !== "running" && job.status !== "queued")
          throw new Error(job.error_message || "Layer separation stopped.");
        timer = setTimeout(poll, 2200);
      } catch (cause) {
        if (!cancelled) {
          setError(
            cause instanceof Error ? cause.message : "Job status unavailable.",
          );
          if (
            cause instanceof TypeError ||
            (cause instanceof ApiError && cause.status >= 500)
          ) {
            timer = setTimeout(poll, 4000);
          } else {
            setBusy(false);
            router.replace(path, { scroll: false });
          }
        }
      }
    }
    void poll();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [jobId, doc.asset.campaign_id, id, path, router]);

  function update(index: number, changes: Partial<Layer>) {
    setLayers((current) =>
      current.map((item, i) => (i === index ? { ...item, ...changes } : item)),
    );
    if (view === "Saved image") setView("Composite");
  }

  async function save(action: "variant" | "cut" | "auto") {
    setBusy(true);
    setError("");
    try {
      if (action === "auto") {
        requestKey.current ??= crypto.randomUUID();
        const job = await decomposeImage(id, requestKey.current);
        requestKey.current = null;
        router.replace(`${path}?job=${encodeURIComponent(job.id)}`, {
          scroll: false,
        });
      } else {
        const version =
          action === "cut"
            ? await cutProduct(id, points!)
            : await saveLayerVariant(id, layers);
        router.push(`/studio/library/${version.id}${in3D ? "?view=3d" : ""}`);
      }
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : "The edit could not be saved.",
      );
      setBusy(false);
    }
  }

  return (
    <div>
      <Link href="/studio/library" className={linkClass}>
        Asset library
      </Link>
      <div className="mt-4">
        <PageHeader
          eyebrow={campaign?.name ?? "Studio"}
          title="Layer editor"
          action={
            doc.source_asset_id ? (
              <Link
                className={linkClass}
                href={`/studio/library/${doc.source_asset_id}`}
              >
                Open source version
              </Link>
            ) : undefined
          }
        />
      </div>
      <div className="mt-6 grid gap-8 lg:grid-cols-[minmax(0,1.5fr)_minmax(240px,0.7fr)]">
        <section>
          <div className="mb-3 flex flex-wrap gap-1" aria-label="Preview mode">
            {modes.map(({ name: mode }) => (
              <button
                key={mode}
                disabled={points !== null}
                aria-pressed={view === mode}
                onClick={() => setView(mode)}
                className={`inline-flex items-center gap-1.5 rounded-sm px-3 py-2 text-sm ${view === mode ? "bg-ink text-canvas" : "text-ink-muted"}`}
              >
                {mode === "3D layers" && <Box size={15} aria-hidden="true" />}
                {mode}
              </button>
            ))}
          </div>
          {in3D ? (
            <LayerStackView
              assetId={id}
              originalLayers={doc.layers}
              layers={layers}
              selected={selected}
              onSelect={setSelected}
              ratio={(doc.asset.width || 640) / (doc.asset.height || 800)}
            />
          ) : (
            <div className="flex min-h-52 items-center justify-center overflow-hidden border border-line bg-bronze-soft">
              <div
                className="relative inline-flex max-w-full"
                style={{
                  background:
                    "repeating-conic-gradient(#e3dfda 0 25%, #f7f5f2 0 50%) 0 / 16px 16px",
                }}
              >
                <Image
                  unoptimized
                  width={doc.asset.width ?? 640}
                  height={doc.asset.height ?? 800}
                  alt={`${campaign?.name ?? "Product image"} · ${view}`}
                  className="block h-auto max-h-[65vh] w-auto max-w-full object-contain"
                  src={savedView || !preview ? assetFileUrl(id) : preview.url}
                />
                {points !== null && (
                  <svg
                    tabIndex={0}
                    aria-label="Product outline. Use arrow keys to move and Enter to add a point."
                    onKeyDown={(event) => {
                      if (locked || points.length >= 128) return;
                      if (event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        setPoints([...points, cursor]);
                        return;
                      }
                      const step = event.shiftKey ? 0.05 : 0.01;
                      const offsets: Record<string, number[]> = {
                        ArrowLeft: [-step, 0],
                        ArrowRight: [step, 0],
                        ArrowUp: [0, -step],
                        ArrowDown: [0, step],
                      };
                      const offset = offsets[event.key];
                      if (offset) {
                        event.preventDefault();
                        setCursor(
                          cursor.map((value, i) =>
                            Math.min(1, Math.max(0, value + offset[i])),
                          ),
                        );
                      }
                    }}
                    viewBox="0 0 1 1"
                    preserveAspectRatio="none"
                    className="group absolute inset-0 h-full w-full cursor-crosshair touch-manipulation"
                    onClick={(event) => {
                      if (locked || points.length >= 128) return;
                      const rect = event.currentTarget.getBoundingClientRect();
                      setPoints([
                        ...points,
                        [
                          (event.clientX - rect.left) / rect.width,
                          (event.clientY - rect.top) / rect.height,
                        ],
                      ]);
                    }}
                  >
                    <circle
                      className="hidden group-focus-visible:block"
                      cx={cursor[0]}
                      cy={cursor[1]}
                      r=".012"
                      fill="white"
                      stroke="#372719"
                      strokeWidth="2"
                      vectorEffect="non-scaling-stroke"
                    />
                    <polygon
                      points={points.map((p) => p.join(",")).join(" ")}
                      fill="#fff5"
                      stroke="#372719"
                      strokeWidth="2"
                      vectorEffect="non-scaling-stroke"
                    />
                    {points.map(([x, y], i) => (
                      <ellipse
                        key={i}
                        cx={x}
                        cy={y}
                        rx=".006"
                        ry=".006"
                        fill="white"
                        stroke="#372719"
                        strokeWidth="1"
                        vectorEffect="non-scaling-stroke"
                      />
                    ))}
                  </svg>
                )}
              </div>
            </div>
          )}
          {!in3D &&
            !savedView &&
            !previewError &&
            (preview?.layers !== layers || preview?.solo !== solo) && (
              <p role="status" className="mt-2 text-xs text-ink-muted">
                Updating preview…
              </p>
            )}
          {previewError && !in3D && !savedView && (
            <p role="alert" className="mt-2 text-sm text-danger">
              {previewError}
            </p>
          )}
          <p className="mt-3 text-xs text-ink-muted">
            {doc.asset.width} × {doc.asset.height} px ·{" "}
            {doc.asset.origin === "sample" ? "Sample" : "Live"}
          </p>
          <a className={linkClass} href={`${assetFileUrl(id)}?download=true`}>
            Download saved image
          </a>
        </section>
        <fieldset disabled={locked} className="min-w-0 space-y-6">
          <section>
            <h2 className="mb-3 font-display text-2xl">Layers</h2>
            <div className="divide-y divide-line border-y border-line">
              {layers
                .map((item, i) => (
                  <div
                    key={i}
                    className={`flex items-center ${i === selected ? "bg-bronze-soft" : ""}`}
                  >
                    <button
                      className="flex-1 px-3 py-3 text-left text-sm"
                      aria-pressed={selected === i}
                      onClick={() => setSelected(i)}
                    >
                      {item.name}
                    </button>
                    <button
                      aria-label={`${item.visible ? "Hide" : "Show"} ${item.name}`}
                      aria-pressed={item.visible}
                      disabled={points !== null}
                      className="p-3"
                      onClick={() => update(i, { visible: !item.visible })}
                    >
                      {item.visible ? <Eye size={16} /> : <EyeOff size={16} />}
                    </button>
                  </div>
                ))
                .reverse()}
            </div>
          </section>
          {points === null ? (
            <>
              <section className="space-y-3">
                <h2 className="text-sm font-medium">{layer.name} color</h2>
                <div className="flex flex-wrap items-center gap-2">
                  {swatches.map((color) => (
                    <button
                      key={color}
                      aria-label={`Use ${color}`}
                      aria-pressed={layer.color === color}
                      className="grid size-8 place-items-center rounded-full border border-ink/20"
                      style={{ backgroundColor: color }}
                      onClick={() => update(selected, { color })}
                    >
                      {layer.color === color && (
                        <Check
                          size={16}
                          className="rounded-full bg-white text-black"
                        />
                      )}
                    </button>
                  ))}
                  <input
                    type="color"
                    aria-label="Custom layer color"
                    value={layer.color ?? "#808080"}
                    className="h-8 w-9 cursor-pointer"
                    onChange={(event) =>
                      update(selected, { color: event.target.value })
                    }
                  />
                </div>
                <button
                  disabled={!layer.color}
                  className={linkClass + " disabled:opacity-40"}
                  onClick={() => update(selected, { color: null })}
                >
                  Restore original color
                </button>
              </section>
              <label className="block text-sm font-medium">
                Surface texture
                <select
                  className="mt-2 block w-full rounded-sm border border-line bg-elevated p-2 font-normal"
                  value={layer.texture}
                  onChange={(event) =>
                    update(selected, {
                      texture: event.target.value as Layer["texture"],
                    })
                  }
                >
                  {Object.entries(textures).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <button
                className={primaryClass("w-full")}
                disabled={!dirty}
                onClick={() => save("variant")}
              >
                Save as new version
              </button>
              {layers.length === 1 && (
                <div className="space-y-3 border-t border-line pt-4">
                  <h2 className="font-display text-xl">Separate image</h2>
                  <p className="text-sm leading-6 text-ink-muted">
                    Trace the product to create a cutout and a background layer.
                  </p>
                  <button
                    className={secondaryClass()}
                    disabled={dirty}
                    onClick={() => {
                      setPoints([]);
                      setView("Saved image");
                    }}
                  >
                    Trace product
                  </button>
                  {doc.can_decompose ? (
                    <>
                      <p className="text-sm leading-6 text-ink-muted">
                        Auto-separation sends this saved image to Nano Banana 3 and
                        starts a paid job.
                      </p>
                      <button
                        className={secondaryClass()}
                        disabled={dirty}
                        onClick={() => save("auto")}
                      >
                        Separate with Nano Banana 3
                      </button>
                    </>
                  ) : (
                    <p className="text-xs leading-5 text-ink-muted">
                      Auto-separation is available in live mode with an OpenRouter
                      or Gemini API key.
                    </p>
                  )}
                </div>
              )}
            </>
          ) : (
            <section className="space-y-3">
              <h2 className="font-display text-xl">Product outline</h2>
              <p className="text-sm leading-6 text-ink-muted">
                Click around the product edge, then save the cutout.{" "}
                {points.length} points selected.
              </p>
              <div className="flex flex-wrap gap-2">
                <button
                  className={secondaryClass()}
                  disabled={!points.length}
                  onClick={() => setPoints(points.slice(0, -1))}
                >
                  Undo point
                </button>
                <button
                  className={secondaryClass()}
                  onClick={() => {
                    setPoints(null);
                    setView("Composite");
                  }}
                >
                  Cancel
                </button>
              </div>
              <button
                className={primaryClass()}
                disabled={points.length < 3}
                onClick={() => save("cut")}
              >
                Save cutout version
              </button>
            </section>
          )}
        </fieldset>
      </div>
      <p role="status" className="mt-4 text-sm text-ink-muted">
        {jobId
          ? "Separating layers with Nano Banana 3. This may take several minutes."
          : busy
            ? "Saving…"
            : ""}
      </p>
      {error && (
        <p role="alert" className="mt-2 text-sm text-danger">
          {error}
        </p>
      )}
    </div>
  );
}
