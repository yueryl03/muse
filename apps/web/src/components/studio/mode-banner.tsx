"use client";

import { useEffect, useState } from "react";

const demoCopy = "Demo mode. Sample assets, not live model output.";
const liveCopy =
  "Live mode. Provider calls use the configured APIs. This studio still shows sample campaign data.";

export function ModeBanner() {
  const [copy, setCopy] = useState(demoCopy);

  useEffect(() => {
    const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    const controller = new AbortController();
    fetch(`${base}/v1/mode`, { signal: controller.signal })
      .then((response) => (response.ok ? response.json() : Promise.reject()))
      .then((body: { mode?: string }) => {
        setCopy(body.mode === "live" ? liveCopy : demoCopy);
      })
      .catch(() => {
        setCopy(demoCopy);
      });
    return () => controller.abort();
  }, []);

  return (
    <p className="border-b border-line bg-bronze-soft px-4 py-2 text-center text-xs tracking-wide text-ink">
      {copy}
    </p>
  );
}
