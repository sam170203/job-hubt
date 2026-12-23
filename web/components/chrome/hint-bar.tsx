"use client";

import { usePathname } from "next/navigation";
import { useJobs } from "@/lib/jobs-context";

interface Hint {
  keys: string[];
  label: string;
}

function hintsFor(path: string): Hint[] {
  if (path.startsWith("/inbox")) {
    return [
      { keys: ["J", "K"], label: "navigate" },
      { keys: ["A"], label: "apply" },
      { keys: ["S"], label: "save" },
      { keys: ["R"], label: "skip" },
      { keys: ["/"], label: "search" },
      { keys: ["⌘", "K"], label: "command" },
    ];
  }
  if (path.startsWith("/tracker")) {
    return [
      { keys: ["drag"], label: "move card" },
      { keys: ["J", "K"], label: "navigate table" },
      { keys: ["↵"], label: "open jd" },
      { keys: ["⌘", "K"], label: "command" },
      { keys: ["G", "I"], label: "→ inbox" },
    ];
  }
  return [
    { keys: ["⌘", "K"], label: "command" },
    { keys: ["G", "I"], label: "→ inbox" },
    { keys: ["G", "T"], label: "→ tracker" },
  ];
}

export function HintBar() {
  const path = usePathname();
  const hints = hintsFor(path);
  const { apiStatus } = useJobs();

  return (
    <div className="sticky bottom-0 z-30 border-t border-[var(--border)] bg-[var(--bg)]/85 backdrop-blur">
      <div className="mx-auto flex h-7 max-w-[1600px] items-center justify-between gap-4 px-3 font-mono text-[10.5px] text-[var(--text-mute)]">
        <div className="flex items-center gap-4 overflow-hidden">
          {hints.map((h, i) => (
            <span key={i} className="flex items-center gap-1.5 whitespace-nowrap">
              {h.keys.map((k, j) => (
                <kbd key={j} className="term-kbd">
                  {k}
                </kbd>
              ))}
              <span className="text-[var(--text-dim)]">{h.label}</span>
            </span>
          ))}
        </div>
        <div className="hidden items-center gap-3 sm:flex">
          <span>
            <span className="text-[var(--text-dim)]">v</span>1.0.0
          </span>
          <span className="text-[var(--text-mute)]">·</span>
          <span>
            <span className={apiStatus === "offline" ? "text-[var(--red)]" : "text-[var(--acc)]"}>●</span>{" "}
            {apiStatus === "ok" ? "connected" : apiStatus === "offline" ? "offline" : "loading"}
          </span>
        </div>
      </div>
    </div>
  );
}
