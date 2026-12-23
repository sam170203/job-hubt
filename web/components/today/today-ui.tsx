import { cn } from "@/lib/utils";

export function SectionTitle({
  children,
  count,
  countTone = "neutral",
  action,
}: {
  children: React.ReactNode;
  count?: number;
  countTone?: "green" | "amber" | "red" | "blue" | "neutral";
  action?: React.ReactNode;
}) {
  const badgeClass = {
    green:   "bg-green-950/60 text-green-400 ring-1 ring-green-800/50",
    amber:   "bg-amber-950/60 text-amber-400 ring-1 ring-amber-800/50",
    red:     "bg-red-950/60   text-red-400   ring-1 ring-red-800/50",
    blue:    "bg-sky-950/60   text-sky-400   ring-1 ring-sky-800/50",
    neutral: "bg-[var(--bg-2)] text-[var(--text-dim)] ring-1 ring-[var(--border-bright)]",
  }[countTone];

  return (
    <div className="mb-3 flex items-center gap-2">
      <h2 className="text-[11px] font-medium tracking-wide text-[var(--text-dim)] uppercase">
        {children}
      </h2>
      {count !== undefined && (
        <span className={cn("rounded-full px-1.5 py-0.5 font-mono text-[10px] tabular-nums", badgeClass)}>
          {count}
        </span>
      )}
      {action && <div className="ml-auto">{action}</div>}
    </div>
  );
}

export function Card({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={cn("rounded-md border border-[var(--border)] bg-[var(--bg-1)] p-4", className)}>
      {children}
    </div>
  );
}

export function EmptyRow({ children }: { children: React.ReactNode }) {
  return (
    <div className="py-5 text-center text-[11px] text-[var(--text-mute)]">{children}</div>
  );
}

export function Divider() {
  return <div className="my-0.5 h-px bg-[var(--border-dim)]" />;
}

// ── Stat chip used in Weekly Progress ─────────────────────────────────────

export function StatChip({
  label,
  value,
  sub,
  tone = "neutral",
}: {
  label: string;
  value: number | string;
  sub?: string;
  tone?: "green" | "amber" | "blue" | "neutral";
}) {
  const valueClass = {
    green:   "text-green-400",
    amber:   "text-amber-400",
    blue:    "text-sky-400",
    neutral: "text-[var(--text)]",
  }[tone];

  return (
    <div className="flex flex-col gap-0.5 rounded-md border border-[var(--border)] bg-[var(--bg)] px-3 py-2.5">
      <span className="text-[10px] text-[var(--text-mute)]">{label}</span>
      <span className={cn("font-mono text-[22px] font-medium leading-none tabular-nums", valueClass)}>
        {value}
      </span>
      {sub && <span className="text-[9.5px] text-[var(--text-mute)]">{sub}</span>}
    </div>
  );
}

export function LoadError({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div role="alert" className="py-5 text-center text-[11px] text-[var(--red)]">
      {message}{" "}
      <button onClick={onRetry} className="underline underline-offset-2 hover:no-underline">
        Retry
      </button>
    </div>
  );
}
