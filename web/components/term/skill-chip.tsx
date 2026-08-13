import { cn } from "@/lib/utils";

const HOT = new Set([
  "Rust",
  "LLM",
  "Agents",
  "GPU",
  "PyTorch",
  "TypeScript",
  "Go",
  "Postgres",
  "CUDA",
  "Tools",
  "CLI",
  "Realtime",
]);

export function SkillChip({
  label,
  className,
}: {
  label: string;
  className?: string;
}) {
  const hot = HOT.has(label);
  return (
    <span
      className={cn(
        "term-chip",
        hot && "term-chip-acc",
        className,
      )}
    >
      {label}
    </span>
  );
}
