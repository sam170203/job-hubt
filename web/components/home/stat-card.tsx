import { cn } from "@/lib/utils";

export function StatCard({
  label,
  value,
  unit,
  delta,
  tone = "acc",
  spark,
}: {
  label: string;
  value: number | string;
  unit?: string;
  delta?: string;
  tone?: "acc" | "amber" | "cyan" | "red";
  spark?: number[];
}) {
  const colors = {
    acc: "text-[var(--acc)]",
    amber: "text-[var(--amber)]",
    cyan: "text-[var(--cyan)]",
    red: "text-[var(--red)]",
  }[tone];

  return (
    <div className="term-card term-card-glow relative overflow-hidden p-3.5">
      <span className="pointer-events-none absolute top-1 right-1.5 h-1.5 w-1.5 border-t border-r border-[var(--border-bright)]" />
      <span className="pointer-events-none absolute bottom-1 left-1.5 h-1.5 w-1.5 border-b border-l border-[var(--border-bright)]" />
      <div className="font-mono text-[10px] uppercase tracking-[0.18em] text-[var(--text-mute)]">
        {label}
      </div>
      <div className="mt-1.5 flex items-baseline gap-1.5">
        <span className={cn("font-mono text-[34px] leading-none tabular-nums tracking-tight text-glow", colors)}>
          {value}
        </span>
        {unit ? (
          <span className="font-mono text-[12px] text-[var(--text-mute)]">
            {unit}
          </span>
        ) : null}
      </div>
      {delta ? (
        <div className="mt-1 font-mono text-[10.5px] text-[var(--text-dim)]">
          {delta}
        </div>
      ) : null}
      {spark ? <Sparkline values={spark} className={colors} /> : null}
    </div>
  );
}

function Sparkline({
  values,
  className,
}: {
  values: number[];
  className?: string;
}) {
  const max = Math.max(...values, 1);
  const min = Math.min(...values, 0);
  const range = max - min || 1;
  const points = values
    .map((v, i) => {
      const x = (i / (values.length - 1)) * 100;
      const y = 100 - ((v - min) / range) * 100;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  return (
    <svg
      viewBox="0 0 100 100"
      preserveAspectRatio="none"
      className={cn("mt-2 h-7 w-full opacity-80", className)}
    >
      <polyline
        points={points}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}
