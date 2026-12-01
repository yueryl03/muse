"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { primaryClass } from "@/components/studio/buttons";
import { ChoiceField, TextField, AreaField } from "@/components/studio/fields";
import { PageHeader } from "@/components/studio/page-header";
import { StylePreset } from "@/components/studio/style-preset";
import { STYLE_PRESETS } from "@/lib/styles";
import { useStudio } from "@/lib/studio-store";
import type { AspectRatio, OutputFormat, StyleId } from "@/lib/types";

const ratios: { value: AspectRatio; label: string }[] = [
  { value: "1:1", label: "1:1" },
  { value: "4:5", label: "4:5" },
  { value: "3:4", label: "3:4" },
  { value: "16:9", label: "16:9" },
  { value: "9:16", label: "9:16" },
];

const formats: { value: OutputFormat; label: string }[] = [
  { value: "still", label: "Still image" },
  { value: "image-set", label: "Image set" },
  { value: "short-video", label: "Short video" },
];

const accepted = new Set(["image/jpeg", "image/png", "image/webp"]);

export function CampaignForm() {
  const router = useRouter();
  const { createCampaign, persisted } = useStudio();
  const [name, setName] = useState("");
  const [productDescription, setProductDescription] = useState("");
  const [brandIdentity, setBrandIdentity] = useState("");
  const [targetAudience, setTargetAudience] = useState("");
  const [marketingObjective, setMarketingObjective] = useState("");
  const [creativeStyle, setCreativeStyle] = useState<StyleId>("luxury-editorial");
  const [aspectRatio, setAspectRatio] = useState<AspectRatio>("4:5");
  const [outputFormat, setOutputFormat] = useState<OutputFormat>("still");
  const [budgetUsd, setBudgetUsd] = useState("25");
  const [files, setFiles] = useState<{ name: string; url: string; file: File }[]>([]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  function onFiles(list: FileList | null) {
    if (!list) return;
    const next: { name: string; url: string; file: File }[] = [];
    let skipped = false;
    for (const file of Array.from(list).slice(0, 6)) {
      if (!accepted.has(file.type) || file.size > 8_000_000) {
        skipped = true;
        continue;
      }
      next.push({ name: file.name, url: URL.createObjectURL(file), file });
    }
    setFiles((current) => {
      current.forEach((file) => URL.revokeObjectURL(file.url));
      return next;
    });
    setNotice(
      skipped
        ? "Use JPEG, PNG, or WebP under 8MB. Other files were left out."
        : "JPEG, PNG, or WebP under 8MB. The server checks the file again.",
    );
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (pending) return;
    if (!name.trim() || !productDescription.trim()) {
      setError("Add a campaign name and a product description.");
      return;
    }
    const budget = Number(budgetUsd);
    if (!Number.isFinite(budget) || budget < 0) {
      setError("Enter a budget of zero or more.");
      return;
    }
    setPending(true);
    setError("");
    try {
      const id = await createCampaign(
        {
          name: name.trim(),
          productDescription: productDescription.trim(),
          brandIdentity: brandIdentity.trim(),
          targetAudience: targetAudience.trim(),
          marketingObjective: marketingObjective.trim(),
          creativeStyle,
          aspectRatio,
          outputFormat,
          budgetUsd: budget,
          referenceNames: files.map((file) => file.name),
        },
        files.map((file) => file.file),
      );
      router.push(`/studio/campaigns/${id}`);
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "The brief could not be saved.",
      );
      setPending(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="max-w-3xl">
      <PageHeader
        eyebrow="Campaign"
        title="New campaign"
        lede={
          persisted
            ? "The brief is saved in the studio. Opening the direction does not call a model."
            : "The brief stays in this browser until the studio API is reachable. Opening the direction does not call a model."
        }
      />

      <div className="mt-8 grid gap-6">
        <TextField
          label="Campaign name"
          name="name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <AreaField
          label="Product description"
          name="product"
          value={productDescription}
          onChange={(event) => setProductDescription(event.target.value)}
          required
        />
        <div className="grid gap-6 sm:grid-cols-2">
          <AreaField
            label="Brand identity"
            name="brand"
            value={brandIdentity}
            onChange={(event) => setBrandIdentity(event.target.value)}
          />
          <AreaField
            label="Target audience"
            name="audience"
            value={targetAudience}
            onChange={(event) => setTargetAudience(event.target.value)}
          />
        </div>
        <AreaField
          label="Marketing objective"
          name="objective"
          value={marketingObjective}
          onChange={(event) => setMarketingObjective(event.target.value)}
        />

        <fieldset>
          <legend className="text-sm font-medium text-ink">Creative style</legend>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {STYLE_PRESETS.map((preset) => (
              <StylePreset
                key={preset.id}
                preset={preset}
                selected={creativeStyle === preset.id}
                onSelect={() => setCreativeStyle(preset.id)}
              />
            ))}
          </div>
        </fieldset>

        <div className="grid gap-6 sm:grid-cols-3">
          <ChoiceField
            label="Aspect ratio"
            value={aspectRatio}
            onChange={(value) => setAspectRatio(value as AspectRatio)}
            options={ratios}
          />
          <ChoiceField
            label="Output format"
            value={outputFormat}
            onChange={(value) => setOutputFormat(value as OutputFormat)}
            options={formats}
          />
          <TextField
            label="Budget (USD)"
            name="budget"
            type="number"
            min={0}
            step="1"
            value={budgetUsd}
            onChange={(event) => setBudgetUsd(event.target.value)}
          />
        </div>

        <div className="flex flex-col gap-2">
          <label htmlFor="references" className="text-sm font-medium">
            Product reference images
          </label>
          <input
            id="references"
            name="references"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            multiple
            onChange={(event) => onFiles(event.target.files)}
            className="text-sm text-ink-muted file:mr-3 file:border file:border-line file:bg-elevated file:px-3 file:py-2 file:text-sm file:text-ink"
          />
          {notice ? <p className="text-xs text-ink-muted">{notice}</p> : null}
          {files.length > 0 ? (
            <ul className="mt-2 grid grid-cols-3 gap-3 sm:grid-cols-4">
              {files.map((file) => (
                <li key={file.url}>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={file.url}
                    alt={file.name}
                    className="aspect-square w-full border border-line object-cover"
                  />
                  <p className="mt-1 truncate text-xs text-ink-muted">{file.name}</p>
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      </div>

      {error ? <p className="mt-6 text-sm text-danger">{error}</p> : null}

      <div className="mt-8">
        <button type="submit" className={primaryClass()} disabled={pending}>
          {pending ? "Drafting direction…" : "Open creative direction"}
        </button>
      </div>
    </form>
  );
}
