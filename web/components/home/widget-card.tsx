import { cn } from "@/lib/utils";

export function WidgetCard({
  title,
  hint,
  children,
  className,
  asideRight,
}: {
  title: string;
  hint?: string;
  children: React.ReactNode;
  className?: string;
  asideRight?: React.ReactNode;
}) {
  return (
    <section
      className={cn(
        "term-card term-card-glow relative overflow-hidden",
        className,
      )}
    >
      <header className="flex items-center justify-between gap-3 border-b border-[var(--border)] px-3.5 py-2">
        <div className="flex items-center gap-2 font-mono text-[10.5px] uppercase tracking-[0.16em] text-[var(--text-mute)]">
          <span className="text-[var(--acc)]">▸</span>
          <span className="text-[var(--text-dim)]">{title}</span>
          {hint ? (
            <span className="ml-1 text-[var(--text-mute)] normal-case tracking-normal">
              {hint}
            </span>
          ) : null}
        </div>
        {asideRight}
      </header>
      <div className="p-3.5">{children}</div>
    </section>
  );
}
