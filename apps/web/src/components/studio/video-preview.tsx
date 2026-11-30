"use client";

import { useState } from "react";
import { SampleStill } from "@/components/samples/sample-still";
import { primaryClass } from "@/components/studio/buttons";
import { ChoiceField, AreaField } from "@/components/studio/fields";
import { PageHeader } from "@/components/studio/page-header";

export function VideoPreview() {
  const [motion, setMotion] = useState(
    "A slow push toward the bottle, with the label staying sharp.",
  );
  const [camera, setCamera] = useState("push-in");
  const [duration, setDuration] = useState("6");
  const [note, setNote] = useState("");

  return (
    <div>
      <PageHeader
        eyebrow="Video"
        title="Video studio"
        lede="Image-to-video will run as a background Seedance job. This page previews the controls and a sample storyboard frame."
      />
      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div className="relative border border-line">
          <SampleStill id="northline" className="aspect-video w-full" />
          <span className="absolute top-3 left-3 bg-canvas/90 px-2 py-1 text-[11px] tracking-[0.12em] uppercase">
            Sample
          </span>
        </div>
        <form
          className="space-y-5"
          onSubmit={(event) => {
            event.preventDefault();
            setNote(
              "Video jobs start in a later milestone. Nothing was submitted.",
            );
          }}
        >
          <AreaField
            label="Motion description"
            value={motion}
            onChange={(event) => setMotion(event.target.value)}
          />
          <ChoiceField
            label="Camera movement"
            value={camera}
            onChange={setCamera}
            options={[
              { value: "push-in", label: "Push in" },
              { value: "locked", label: "Locked off" },
              { value: "orbit", label: "Slow orbit" },
            ]}
          />
          <ChoiceField
            label="Duration"
            value={duration}
            onChange={setDuration}
            options={[
              { value: "4", label: "4 seconds" },
              { value: "6", label: "6 seconds" },
              { value: "8", label: "8 seconds" },
            ]}
          />
          <button type="submit" className={primaryClass()}>
            Queue video
          </button>
          {note ? <p className="text-sm text-ink-muted">{note}</p> : null}
        </form>
      </div>
    </div>
  );
}
