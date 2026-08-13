import { NextResponse } from "next/server";
import { TRACKED_COMPANIES } from "@/lib/ingestion/companies";
import { fetchGreenhouseJobs } from "@/lib/ingestion/greenhouse";
import { fetchLeverJobs } from "@/lib/ingestion/lever";
import { jobKey } from "@/lib/ingestion/normalize";
import type { Job } from "@/lib/types";

export const dynamic = "force-dynamic";

export interface SyncResponse {
  jobs: Job[];
  count: number;
  syncedAt: string;
  companies: { total: number; succeeded: number };
  sources: { greenhouse: number; lever: number };
}

export async function GET(): Promise<NextResponse<SyncResponse>> {
  const syncedAt = new Date().toISOString();

  // Fan out to all sources in parallel; failures never block the response
  const fetches = TRACKED_COMPANIES.map((company) => {
    if (company.ats === "greenhouse") return fetchGreenhouseJobs(company);
    if (company.ats === "lever") return fetchLeverJobs(company);
    return Promise.resolve([] as Job[]);
  });

  const results = await Promise.allSettled(fetches);

  // Deduplicate: primary key is the ATS job id; secondary dedup by company+title
  const byId = new Map<string, Job>();
  const byKey = new Map<string, string>(); // dedup key → job id

  let succeeded = 0;
  const sourceCounts = { greenhouse: 0, lever: 0 };

  for (const result of results) {
    if (result.status !== "fulfilled" || result.value.length === 0) continue;
    succeeded++;
    for (const job of result.value) {
      // Primary dedup: ATS id
      if (byId.has(job.id)) continue;
      // Secondary dedup: same company + normalized title
      const dk = jobKey(job.company, job.title);
      const existing = byKey.get(dk);
      if (existing) {
        // Keep the newer one
        const prev = byId.get(existing)!;
        if (job.postedAt > prev.postedAt) {
          byId.delete(existing);
          byId.set(job.id, job);
          byKey.set(dk, job.id);
        }
        continue;
      }
      byId.set(job.id, job);
      byKey.set(dk, job.id);
      if (job.source === "greenhouse") sourceCounts.greenhouse++;
      else if (job.source === "lever") sourceCounts.lever++;
    }
  }

  const jobs = Array.from(byId.values()).sort(
    (a, b) => b.postedAt.localeCompare(a.postedAt),
  );

  return NextResponse.json({
    jobs,
    count: jobs.length,
    syncedAt,
    companies: { total: TRACKED_COMPANIES.length, succeeded },
    sources: sourceCounts,
  });
}
