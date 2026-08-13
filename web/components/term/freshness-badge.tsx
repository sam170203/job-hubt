import { cn } from "@/lib/utils";

export type Freshness = "new-24h" | "new-72h" | null;

export function getFreshness(discoveredAt: string | undefined): Freshness {
  if (!discoveredAt) return null;
  const age = Date.now() - new Date(discoveredAt).getTime();
  if (age < 86_400_000) return "new-24h";   // < 24h
  if (age < 259_200_000) return "new-72h";  // < 72h
  return null;
}

export function FreshnessBadge({
  discoveredAt,
  className,
}: {
  discoveredAt: string | undefined;
  className?: string;
}) {
  const freshness = getFreshness(discoveredAt);
  if (!freshness) return null;

  return freshness === "new-24h" ? (
    <span
      className={cn(
        "inline-flex items-center rounded-[2px] border border-[rgba(74,222,128,.5)] bg-[rgba(74,222,128,.1)] px-1 font-mono text-[9px] font-medium text-[var(--acc)]",
        className,
      )}
    >
      NEW
    </span>
  ) : (
    <span
      className={cn(
        "inline-flex items-center rounded-[2px] border border-[rgba(103,232,249,.35)] bg-[rgba(103,232,249,.06)] px-1 font-mono text-[9px] text-[var(--cyan)]",
        className,
      )}
    >
      72h
    </span>
  );
}
