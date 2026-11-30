"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ModeBanner } from "@/components/studio/mode-banner";
import { ThemeToggle } from "@/components/studio/theme-toggle";
import { cn } from "cn";

const links = [
  { href: "/studio", label: "Studio" },
  { href: "/studio/campaigns/new", label: "New campaign" },
  { href: "/studio/generation", label: "Generation" },
  { href: "/studio/compare", label: "Compare" },
  { href: "/studio/video", label: "Video" },
  { href: "/studio/library", label: "Library" },
  { href: "/studio/monitoring", label: "Monitoring" },
];

function current(pathname: string, href: string) {
  if (href === "/studio") {
    return (
      pathname === "/studio" ||
      (pathname.startsWith("/studio/campaigns/") &&
        pathname !== "/studio/campaigns/new")
    );
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function Shell({ children }: { children: ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="min-h-full bg-canvas text-ink">
      <div className="sticky top-0 z-30">
        <ModeBanner />
      </div>
      <div className="md:grid md:grid-cols-[220px_minmax(0,1fr)]">
        <aside className="border-b border-line bg-elevated md:min-h-[calc(100vh-37px)] md:border-r md:border-b-0">
          <div className="flex items-center justify-between px-4 py-4">
            <Link href="/" className="font-display text-lg tracking-tight">
              Muse
            </Link>
            <ThemeToggle />
          </div>
          <nav className="flex flex-wrap gap-1 px-3 pb-3 md:flex-col md:flex-nowrap md:pb-8">
            {links.map((link) => {
              const active = current(pathname, link.href);
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "shrink-0 px-3 py-2 text-sm transition-colors",
                    active
                      ? "bg-bronze-soft text-ink"
                      : "text-ink-muted hover:text-ink",
                  )}
                >
                  {link.label}
                </Link>
              );
            })}
          </nav>
        </aside>
        <main className="min-w-0 px-4 py-8 md:px-10 md:py-10">{children}</main>
      </div>
    </div>
  );
}
