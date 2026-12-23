"use client";

import { useJobs } from "@/lib/jobs-context";

/** Says plainly that the data could not be loaded, instead of showing an empty app. */
export function OfflineBanner() {
  const { apiStatus, triggerSync, jobs } = useJobs();
  if (apiStatus !== "offline") return null;
  return (
    <div
      role="alert"
      className="flex items-center justify-center gap-3 border-b border-[var(--red)]/40 bg-[rgba(248,113,113,.08)] px-4 py-2 font-mono text-[11.5px] text-[var(--red)]"
    >
      {jobs.length > 0
        ? "Lost contact with the server. This may be out of date."
        : "Could not load your jobs from the server."}
      <button onClick={triggerSync} className="underline underline-offset-2 hover:no-underline">
        retry
      </button>
    </div>
  );
}
