import type { ReactNode } from "react";

export function PageHeader({
  eyebrow,
  title,
  lede,
  action,
}: {
  eyebrow?: string;
  title: string;
  lede?: string;
  action?: ReactNode;
}) {
  return (
    <header className="flex flex-col gap-5 border-b border-line pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div className="max-w-2xl">
        {eyebrow ? (
          <p className="text-xs tracking-[0.16em] text-bronze uppercase">
            {eyebrow}
          </p>
        ) : null}
        <h1 className="mt-2 font-display text-3xl tracking-tight text-ink sm:text-4xl">
          {title}
        </h1>
        {lede ? (
          <p className="mt-3 text-sm leading-6 text-ink-muted">{lede}</p>
        ) : null}
      </div>
      {action}
    </header>
  );
}
