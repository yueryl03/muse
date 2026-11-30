"use client";

import { useId, type ReactNode } from "react";
import type { StillId } from "@/lib/types";

const labels: Record<StillId, string> = {
  atelier: "Sample still of a fluted perfume bottle",
  hale: "Sample still of a stoneware bowl",
  northline: "Sample still of a field watch",
  lumen: "Sample still of a serum bottle",
  field: "Sample still of a social crop",
  sunday: "Sample still of a morning table",
};

export function SampleStill({
  id,
  className,
}: {
  id: StillId;
  className?: string;
}) {
  const prefix = `${id}-${useId().replace(/:/g, "")}`;
  return (
    <svg
      viewBox="0 0 800 1000"
      className={className}
      role="img"
      aria-label={labels[id]}
      preserveAspectRatio="xMidYMid slice"
    >
      <title>{labels[id]}</title>
      {scenes[id](prefix)}
    </svg>
  );
}

function Grain({ id }: { id: string }) {
  return (
    <>
      <defs>
        <filter id={`${id}-grain`}>
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.85"
            numOctaves="2"
            stitchTiles="stitch"
          />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <filter id={`${id}-shadow`} x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="16" />
        </filter>
      </defs>
      <rect width="800" height="1000" fill={`url(#${id}-bg)`} />
    </>
  );
}

function Finish({ id }: { id: string }) {
  return (
    <rect
      width="800"
      height="1000"
      filter={`url(#${id}-grain)`}
      opacity="0.18"
      style={{ mixBlendMode: "multiply" }}
    />
  );
}

function atelier(id: string) {
  return (
    <>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#F6F1E8" />
          <stop offset="1" stopColor="#E4D3C0" />
        </linearGradient>
        <linearGradient id={`${id}-glass`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#E7D3BE" />
          <stop offset="0.45" stopColor="#F8F3EC" />
          <stop offset="1" stopColor="#B88962" />
        </linearGradient>
      </defs>
      <Grain id={id} />
      <rect x="520" y="0" width="180" height="1000" fill="#E7DDD2" opacity="0.45" />
      <ellipse cx="400" cy="860" rx="150" ry="18" fill="#1E1A16" opacity="0.12" filter={`url(#${id}-shadow)`} />
      <rect x="346" y="250" width="108" height="36" fill="#2A241F" />
      <rect x="360" y="286" width="80" height="28" fill="#5C4636" />
      <path d="M368 314h64c8 18 8 36 0 52h-64c-8-16-8-34 0-52z" fill="#C4A484" />
      <rect x="292" y="360" width="216" height="430" rx="78" fill={`url(#${id}-glass)`} />
      <rect x="330" y="470" width="140" height="96" fill="#F7F3EC" />
      <rect x="348" y="500" width="72" height="4" fill="#1E1A16" opacity="0.7" />
      <rect x="348" y="514" width="48" height="3" fill="#7A5C45" />
      <Finish id={id} />
    </>
  );
}

function hale(id: string) {
  return (
    <>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F7F5F1" />
          <stop offset="1" stopColor="#E7E1D8" />
        </linearGradient>
        <radialGradient id={`${id}-clay`} cx="40%" cy="35%">
          <stop offset="0" stopColor="#F4EFE8" />
          <stop offset="1" stopColor="#D9D0C4" />
        </radialGradient>
      </defs>
      <Grain id={id} />
      <ellipse cx="400" cy="700" rx="210" ry="28" fill="#1E1A16" opacity="0.08" filter={`url(#${id}-shadow)`} />
      <path
        d="M250 560c20 150 80 210 150 210s130-60 150-210c-40 30-90 48-150 48s-110-18-150-48z"
        fill={`url(#${id}-clay)`}
      />
      <ellipse cx="400" cy="548" rx="170" ry="46" fill="#EFE8DF" />
      <ellipse cx="400" cy="548" rx="120" ry="28" fill="#E4D9CC" />
      <ellipse cx="400" cy="760" rx="70" ry="12" fill="#C9BBA9" />
      <Finish id={id} />
    </>
  );
}

function northline(id: string) {
  return (
    <>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#1A1714" />
          <stop offset="1" stopColor="#0E0C0B" />
        </linearGradient>
        <radialGradient id={`${id}-pool`} cx="68%" cy="42%" r="45%">
          <stop offset="0" stopColor="#3A3128" />
          <stop offset="1" stopColor="#1A1714" stopOpacity="0" />
        </radialGradient>
      </defs>
      <Grain id={id} />
      <rect width="800" height="1000" fill={`url(#${id}-pool)`} />
      <rect x="180" y="690" width="520" height="16" fill="#2A241F" />
      <rect x="430" y="430" width="250" height="28" rx="8" fill="#4A382C" />
      <circle cx="555" cy="444" r="118" fill="#14110F" stroke="#C4A484" strokeWidth="8" />
      <circle cx="555" cy="444" r="96" fill="#1C1916" />
      <path d="M555 444 L555 372" stroke="#C4A484" strokeWidth="4" />
      <path d="M555 444 L610 470" stroke="#E7DDD2" strokeWidth="3" />
      <circle cx="555" cy="444" r="4" fill="#C4A484" />
      <Finish id={id} />
    </>
  );
}

function lumen(id: string) {
  return (
    <>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F7F4EF" />
          <stop offset="1" stopColor="#E7E2DA" />
        </linearGradient>
        <linearGradient id={`${id}-glass`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#F4F1EB" />
          <stop offset="0.5" stopColor="#FFFFFF" />
          <stop offset="1" stopColor="#D9D3CB" />
        </linearGradient>
      </defs>
      <Grain id={id} />
      <ellipse cx="400" cy="820" rx="120" ry="16" fill="#1E1A16" opacity="0.08" filter={`url(#${id}-shadow)`} />
      <rect x="372" y="230" width="56" height="70" rx="28" fill="#F7F4EF" stroke="#D5D0C8" />
      <rect x="360" y="300" width="80" height="18" fill="#F3EEE6" stroke="#D5D0C8" />
      <rect x="330" y="330" width="140" height="420" rx="36" fill={`url(#${id}-glass)`} stroke="#D5D0C8" />
      <rect x="348" y="460" width="104" height="220" fill="#C9D5CC" opacity="0.85" />
      <rect x="360" y="520" width="64" height="3" fill="#1E1A16" opacity="0.55" />
      <Finish id={id} />
    </>
  );
}

function field(id: string) {
  return (
    <>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#E7DDD2" />
          <stop offset="1" stopColor="#F3EEE6" />
        </linearGradient>
      </defs>
      <Grain id={id} />
      <path d="M180 220h280l80 560H220z" fill="#1E1A16" />
      <path d="M460 220h180l-40 560H500z" fill="#3A342E" />
      <rect x="250" y="460" width="90" height="8" fill="#C4A484" />
      <Finish id={id} />
    </>
  );
}

function sunday(id: string) {
  return (
    <>
      <defs>
        <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#F3E6D4" />
          <stop offset="0.55" stopColor="#E9D7C3" />
          <stop offset="1" stopColor="#D7C3AA" />
        </linearGradient>
      </defs>
      <Grain id={id} />
      <rect x="0" y="0" width="260" height="1000" fill="#F7F1E8" opacity="0.55" />
      <rect x="120" y="620" width="560" height="18" fill="#CDB79A" />
      <ellipse cx="470" cy="612" rx="70" ry="16" fill="#EFE4D4" />
      <path d="M430 470h80v130h-80z" fill="#F7F1E8" />
      <path d="M445 430h50v40h-50z" fill="#E7DDD2" />
      <ellipse cx="470" cy="600" rx="46" ry="12" fill="#E4D5C2" />
      <Finish id={id} />
    </>
  );
}

const scenes: Record<StillId, (id: string) => ReactNode> = {
  atelier,
  hale,
  northline,
  lumen,
  field,
  sunday,
};
