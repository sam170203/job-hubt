import { cn } from "@/lib/utils";

export function MatchScore({
  value,
  size = "md",
  className,
}: {
  value: number | null;
  size?: "sm" | "md";
  className?: string;
}) {
  if (value === null) {
    return (
      <span
        className={cn(
          "inline-flex items-center gap-1 rounded-[3px] border border-[var(--border-bright)] font-mono text-[var(--text-mute)]",
          size === "sm" ? "h-5 px-1.5 text-[10.5px]" : "h-6 px-2 text-[11.5px]",
          className,
        )}
        title="Not scored yet"
      >
        <span className="opacity-70">match</span>—
      </span>
    );
  }

  const pct = Math.round(value * 100);
  const tone =
    value >= 0.85 ? "high" : value >= 0.7 ? "mid" : "low";
  const colors = {
    high: "text-[var(--acc)] border-[rgba(74,222,128,.45)] bg-[rgba(74,222,128,.08)] shadow-[0_0_18px_rgba(74,222,128,0.18)]",
    mid: "text-[var(--amber)] border-[rgba(245,217,124,.45)] bg-[rgba(245,217,124,.06)]",
    low: "text-[var(--red)] border-[rgba(248,113,113,.45)] bg-[rgba(248,113,113,.06)]",
  }[tone];

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-[3px] border font-mono tabular-nums",
        size === "sm" ? "h-5 px-1.5 text-[10.5px]" : "h-6 px-2 text-[11.5px]",
        colors,
        className,
      )}
      title={`Match score · ${pct}%`}
    >
      <span className="opacity-70">match</span>
      <span className="font-medium">{pct.toString().padStart(2, "0")}</span>
      <span className="opacity-50">%</span>
    </span>
  );
}
