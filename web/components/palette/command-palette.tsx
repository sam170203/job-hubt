"use client";

import { Command } from "cmdk";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { useCommandPalette, commandPalette } from "./palette-store";
import { useSignOut } from "@/components/auth/auth-gate";
import { useJobs } from "@/lib/jobs-context";
import {
  Inbox,
  Kanban,
  Terminal,
  ArrowUpRight,
  CheckSquare,
  Bookmark,
  EyeOff,
  RotateCw,
  LogOut,
  CalendarDays,
  FileText,
  GraduationCap,
} from "lucide-react";

const PAGES = [
  { kind: "page", id: "home", label: "goto home", path: "/", glyph: "~", icon: Terminal },
  { kind: "page", id: "inbox", label: "goto inbox", path: "/inbox", glyph: "~/inbox", icon: Inbox },
  { kind: "page", id: "tracker", label: "goto tracker", path: "/tracker", glyph: "~/tracker", icon: Kanban },
  { kind: "page", id: "day", label: "goto today", path: "/today", glyph: "~/today", icon: CalendarDays },
  { kind: "page", id: "resumes", label: "goto resumes", path: "/resumes", glyph: "~/resumes", icon: FileText },
  { kind: "page", id: "skills", label: "goto skills", path: "/skills", glyph: "~/skills", icon: GraduationCap },
];

export function CommandPalette() {
  const isOpen = useCommandPalette((s) => s.get().isOpen);
  const router = useRouter();
  const [search, setSearch] = useState("");
  const signOut = useSignOut();
  const { jobs, states, saveJob, markApplied, rejectJob, triggerSync } = useJobs();

  // global hotkey listener
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const meta = e.metaKey || e.ctrlKey;
      if (meta && e.key.toLowerCase() === "k") {
        e.preventDefault();
        commandPalette.toggle();
        return;
      }
      // simple G-chord (g then i/t/h) — light implementation, ignores if typing
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable)) return;
      if (e.key === "g") {
        const onSecond = (e2: KeyboardEvent) => {
          window.removeEventListener("keydown", onSecond);
          const page = PAGES.find((p) => p.id[0] === e2.key);
          if (page) router.push(page.path);
        };
        window.addEventListener("keydown", onSecond, { once: true });
        setTimeout(() => window.removeEventListener("keydown", onSecond), 1200);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [router]);

  function close() {
    setSearch("");
    commandPalette.close();
  }

  function goto(path: string) {
    router.push(path);
    close();
  }

  const jobItems = useMemo(() => {
    return jobs.map((j) => ({
      ...j,
      state: states[j.id],
    }));
  }, [jobs, states]);

  return (
    <Dialog
      open={isOpen}
      onOpenChange={(o) => (o ? commandPalette.open() : close())}
    >
      <DialogTitle className="sr-only">Command palette</DialogTitle>
      <DialogDescription className="sr-only">
        Run commands or jump to anywhere in JobOS.
      </DialogDescription>
      <DialogContent
        showCloseButton={false}
        className="top-[20%] translate-y-0 max-w-[640px] gap-0 overflow-hidden rounded-md border border-[var(--border-bright)] bg-[var(--bg-elev)]/95 p-0 shadow-[0_30px_80px_-20px_rgba(0,0,0,0.7),0_0_0_1px_rgba(74,222,128,0.08)] backdrop-blur-xl"
      >
        <Command
          className="font-mono"
          loop
          shouldFilter
        >
          {/* prompt header */}
          <div className="flex items-center gap-2 border-b border-[var(--border)] px-3 py-2.5 text-[var(--acc)]">
            <span className="select-none text-[15px] leading-none">›</span>
            <Command.Input
              value={search}
              onValueChange={setSearch}
              autoFocus
              placeholder="run command, jump to job, fuzzy search company…"
              className="h-5 w-full bg-transparent text-[13px] tracking-tight text-[var(--text)] outline-none placeholder:text-[var(--text-mute)]"
            />
            <span className="text-[10px] uppercase text-[var(--text-mute)]">
              esc
            </span>
            <kbd className="term-kbd">esc</kbd>
          </div>

          <Command.List className="max-h-[420px] overflow-y-auto px-1 py-1.5">
            <Command.Empty className="px-3 py-8 text-center text-[11.5px] text-[var(--text-mute)]">
              <span className="text-[var(--text-dim)]">grep:</span> no matches
              for <span className="text-[var(--text)]">&quot;{search}&quot;</span>
            </Command.Empty>

            {/* navigation */}
            <Group label="nav" hint="goto">
              {PAGES.map((p) => (
                <Item
                  key={p.id}
                  value={`nav-${p.id} ${p.label}`}
                  onSelect={() => goto(p.path)}
                  leading={<p.icon className="h-3.5 w-3.5" strokeWidth={1.5} />}
                  meta={p.glyph}
                  shortcut={["g", p.id[0]]}
                >
                  <span className="text-[var(--text)]">{p.label}</span>
                </Item>
              ))}
            </Group>

            {/* system actions */}
            <Group label="system" hint="action">
              <Item
                value="refresh reload jobs"
                onSelect={() => {
                  triggerSync();
                  close();
                }}
                leading={<RotateCw className="h-3.5 w-3.5" strokeWidth={1.5} />}
              >
                <span className="text-[var(--text)]">refresh jobs</span>
              </Item>
              <Item
                value="sign out log out"
                onSelect={signOut}
                leading={<LogOut className="h-3.5 w-3.5" strokeWidth={1.5} />}
              >
                <span className="text-[var(--text)]">sign out</span>
              </Item>
            </Group>

            {/* jobs */}
            <Group label="jobs" hint="↵ to mark applied · ⇧↵ to save">
              {jobItems.map((j) => (
                <Item
                  key={j.id}
                  value={`${j.company} ${j.title} ${j.skills.join(" ")}`}
                  onSelect={() => {
                    markApplied(j.id);
                    close();
                  }}
                  leading={
                    <span className="text-[10px] text-[var(--acc)]/70">
                      {j.matchScore === null ? "—" : String(Math.round(j.matchScore * 100)).padStart(2, "0")}
                    </span>
                  }
                  meta={j.workMode ?? undefined}
                  hover={
                    <div className="flex items-center gap-1">
                      <ChipAction
                        icon={CheckSquare}
                        label="apply"
                        onClick={(e) => {
                          e.stopPropagation();
                          markApplied(j.id);
                          close();
                        }}
                      />
                      <ChipAction
                        icon={Bookmark}
                        label="save"
                        onClick={(e) => {
                          e.stopPropagation();
                          saveJob(j.id);
                          close();
                        }}
                      />
                      <ChipAction
                        icon={EyeOff}
                        label="hide"
                        onClick={(e) => {
                          e.stopPropagation();
                          rejectJob(j.id);
                          close();
                        }}
                      />
                      <ChipAction
                        icon={ArrowUpRight}
                        label="url"
                        onClick={(e) => {
                          e.stopPropagation();
                          window.open(j.url, "_blank", "noopener,noreferrer");
                        }}
                      />
                    </div>
                  }
                >
                  <span className="text-[var(--cyan)]/90">{j.company}</span>
                  <span className="mx-1 text-[var(--text-mute)]">·</span>
                  <span className="text-[var(--text)]">{j.title}</span>
                  <span className="ml-1 text-[var(--text-mute)]">
                    {j.location}
                  </span>
                </Item>
              ))}
            </Group>
          </Command.List>

          {/* footer */}
          <div className="flex items-center justify-between gap-3 border-t border-[var(--border)] bg-[var(--bg-1)]/60 px-3 py-1.5 text-[10px] text-[var(--text-mute)]">
            <div className="flex items-center gap-3">
              <span className="flex items-center gap-1">
                <kbd className="term-kbd">↵</kbd> select
              </span>
              <span className="flex items-center gap-1">
                <kbd className="term-kbd">↑</kbd>
                <kbd className="term-kbd">↓</kbd> navigate
              </span>
              <span className="flex items-center gap-1">
                <kbd className="term-kbd">esc</kbd> close
              </span>
            </div>
            <span className="text-[var(--acc)]/80">
              jobos · command palette
            </span>
          </div>
        </Command>
      </DialogContent>
    </Dialog>
  );
}

function Group({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <Command.Group
      heading={
        <div className="flex items-center justify-between gap-2 px-2 py-1 font-mono text-[9.5px] uppercase tracking-[0.18em] text-[var(--text-mute)]">
          <span className="text-[var(--text-dim)]">
            <span className="text-[var(--acc)]">$</span> {label}
          </span>
          {hint ? (
            <span className="text-[var(--text-mute)]">{hint}</span>
          ) : null}
        </div>
      }
    >
      {children}
    </Command.Group>
  );
}

interface ItemProps {
  value: string;
  onSelect: () => void;
  leading?: React.ReactNode;
  meta?: string;
  shortcut?: string[];
  hover?: React.ReactNode;
  disabled?: boolean;
  children: React.ReactNode;
}

function Item({
  value,
  onSelect,
  leading,
  meta,
  shortcut,
  hover,
  disabled,
  children,
}: ItemProps) {
  return (
    <Command.Item
      value={value}
      onSelect={onSelect}
      disabled={disabled}
      className={
        "group/item flex w-full cursor-default items-center gap-2.5 rounded-[3px] px-2 py-1.5 text-[12px] outline-none transition-colors " +
        "data-[selected=true]:bg-[var(--bg-2)] data-[selected=true]:text-[var(--text)] data-[disabled=true]:opacity-50"
      }
    >
      <span className="flex w-5 shrink-0 items-center justify-center text-[var(--text-mute)] group-data-[selected=true]/item:text-[var(--acc)]">
        {leading}
      </span>
      <span className="flex-1 truncate text-left">{children}</span>
      {hover ? (
        <span className="opacity-0 transition-opacity group-data-[selected=true]/item:opacity-100">
          {hover}
        </span>
      ) : null}
      {meta ? (
        <span className="ml-2 shrink-0 text-[10px] text-[var(--text-mute)]">
          {meta}
        </span>
      ) : null}
      {shortcut ? (
        <span className="ml-1 flex shrink-0 items-center gap-0.5">
          {shortcut.map((k, i) => (
            <kbd key={i} className="term-kbd">
              {k}
            </kbd>
          ))}
        </span>
      ) : null}
    </Command.Item>
  );
}

function ChipAction({
  icon: Icon,
  label,
  onClick,
}: {
  icon: React.ComponentType<{ className?: string; strokeWidth?: number }>;
  label: string;
  onClick: (e: React.MouseEvent) => void;
}) {
  return (
    <button
      onClick={onClick}
      className="flex items-center gap-1 rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-1.5 py-0.5 text-[10px] text-[var(--text-dim)] transition-colors hover:border-[var(--acc)]/50 hover:text-[var(--acc)]"
    >
      <Icon className="h-3 w-3" strokeWidth={1.5} />
      {label}
    </button>
  );
}
