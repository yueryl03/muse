import Link from "next/link";
import { ModeBanner } from "@/components/studio/mode-banner";
import { ThemeToggle } from "@/components/studio/theme-toggle";
import { primaryClass } from "@/components/studio/buttons";

export function SiteHeader() {
  return (
    <div className="sticky top-0 z-30 bg-canvas/90 backdrop-blur-sm">
      <ModeBanner />
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 md:px-8">
        <Link href="/" className="font-display text-xl tracking-tight">
          Muse
        </Link>
        <div className="flex items-center gap-3 sm:gap-5">
          <Link
            href="/studio"
            className="hidden text-sm text-ink-muted hover:text-ink sm:inline"
          >
            Studio
          </Link>
          <ThemeToggle />
          <Link href="/studio" className={primaryClass()}>
            Open Studio
          </Link>
        </div>
      </header>
    </div>
  );
}
