import type { StylePreset as StylePresetData } from "@/lib/styles";
import { cn } from "cn";

export function StylePreset({
  preset,
  selected,
  onSelect,
}: {
  preset: StylePresetData;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={selected}
      className={cn(
        "flex w-full flex-col items-start gap-1 border px-4 py-3 text-left transition-colors",
        selected
          ? "border-bronze bg-bronze-soft"
          : "border-line bg-elevated hover:border-ink/30",
      )}
    >
      <span className="text-sm text-ink">{preset.name}</span>
      <span className="text-xs leading-5 text-ink-muted">{preset.description}</span>
    </button>
  );
}
