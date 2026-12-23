"use client";

import { useState } from "react";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { morningIn, SNOOZE_OPTIONS } from "@/lib/snooze";

export function SnoozeMenu({
  onPick,
  children,
}: {
  onPick: (untilIso: string) => void;
  /** One button; it opens the menu. */
  children: React.ReactElement;
}) {
  const [open, setOpen] = useState(false);
  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>{children}</PopoverTrigger>
      <PopoverContent
        align="end"
        className="w-32 gap-0 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-elev)] p-1 font-mono"
      >
        {SNOOZE_OPTIONS.map(({ label, days }) => (
          <button
            key={days}
            onClick={() => {
              setOpen(false);
              onPick(morningIn(days));
            }}
            className="rounded-[2px] px-2 py-1.5 text-left text-[11px] text-[var(--text-dim)] hover:bg-[var(--bg-2)] hover:text-[var(--text)]"
          >
            {label}
          </button>
        ))}
      </PopoverContent>
    </Popover>
  );
}
