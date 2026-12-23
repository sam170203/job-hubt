"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Terminal, Inbox, Kanban, Command, CalendarDays, FileText, GraduationCap, LogOut } from "lucide-react";
import { useSignOut } from "@/components/auth/auth-gate";
import { useCommandPalette } from "@/components/palette/palette-store";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/", label: "home", icon: Terminal, key: "h" },
  { href: "/inbox", label: "inbox", icon: Inbox, key: "i" },
  { href: "/tracker", label: "tracker", icon: Kanban, key: "t" },
  { href: "/today", label: "today", icon: CalendarDays, key: "d" },
  { href: "/resumes", label: "resumes", icon: FileText, key: "r" },
  { href: "/skills", label: "skills", icon: GraduationCap, key: "s" },
];

export function TopNav() {
  const path = usePathname();
  const open = useCommandPalette((s) => s.open);
  const signOut = useSignOut();

  return (
    <div className="border-b border-[var(--border)] bg-[var(--bg)]/60 backdrop-blur">
      <div className="mx-auto flex h-11 max-w-[1600px] items-center gap-1 px-3 font-mono text-xs">
        {NAV.map(({ href, label, icon: Icon, key }) => {
          const active =
            href === "/"
              ? path === "/"
              : path.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              prefetch
              className={cn(
                "group relative flex h-7 items-center gap-2 px-3 transition-all",
                "border border-transparent rounded-[3px]",
                active
                  ? "text-[var(--acc)] bg-[var(--bg-1)] border-[var(--border-bright)]"
                  : "text-[var(--text-dim)] hover:text-[var(--text)] hover:bg-[var(--bg-1)]/60 hover:border-[var(--border)]",
              )}
            >
              <Icon className="h-3.5 w-3.5" strokeWidth={1.5} />
              <span className="tracking-[0.02em]">{label}</span>
              <span
                className={cn(
                  "ml-1 rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-2)] px-1 text-[9px] text-[var(--text-mute)]",
                  active && "border-[var(--acc)]/50 text-[var(--acc)]/80",
                )}
              >
                g {key}
              </span>
            </Link>
          );
        })}

        <div className="mx-2 h-4 w-px bg-[var(--border)]" />

        <div className="text-[10px] text-[var(--text-mute)]">
          <span className="text-[var(--text-dim)]">$</span>{" "}
          career-os --mode=hunt
          <span className="cursor-blink ml-0 text-[var(--acc)]" />
        </div>

        <div className="flex-1" />

        <button
          onClick={() => open()}
          className={cn(
            "group flex h-7 items-center gap-2 rounded-[3px] border px-2.5 transition-all",
            "border-[var(--border-bright)] bg-[var(--bg-1)] text-[var(--text-dim)] hover:border-[var(--acc)]/50 hover:text-[var(--acc)]",
          )}
        >
          <Command className="h-3.5 w-3.5" strokeWidth={1.5} />
          <span className="text-[10.5px] tracking-wider uppercase">
            command
          </span>
          <span className="ml-1 flex items-center gap-1">
            <kbd className="term-kbd">⌘</kbd>
            <kbd className="term-kbd">K</kbd>
          </span>
        </button>
        <button
          onClick={signOut}
          title="Sign out"
          aria-label="Sign out"
          className="flex h-7 w-7 items-center justify-center rounded-[3px] text-[var(--text-mute)] hover:bg-[var(--bg-1)] hover:text-[var(--text)]"
        >
          <LogOut className="h-3.5 w-3.5" strokeWidth={1.5} />
        </button>
      </div>
    </div>
  );
}
