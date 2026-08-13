import type { Job } from "@/lib/types";
import type { CompanyConfig } from "./companies";
import {
  stripHtml,
  extractSkills,
  inferWorkMode,
  inferCountry,
  parseTagline,
  parseExcerpt,
  computeMatchScore,
} from "./normalize";

interface GHLocation {
  name: string;
}

interface GHJob {
  id: number;
  title: string;
  updated_at: string;
  location: GHLocation;
  absolute_url: string;
  content?: string;
}

interface GHResponse {
  jobs: GHJob[];
}

export async function fetchGreenhouseJobs(
  company: CompanyConfig,
  maxJobs = 25,
): Promise<Job[]> {
  const url = `https://boards-api.greenhouse.io/v1/boards/${company.slug}/jobs?content=true`;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 9000);

  try {
    const res = await fetch(url, {
      signal: ctrl.signal,
      headers: { Accept: "application/json" },
      // disable next.js cache — we always want fresh data from the API route
      cache: "no-store",
    });
    clearTimeout(timer);
    if (!res.ok) return [];

    const data: GHResponse = await res.json();
    if (!Array.isArray(data.jobs)) return [];

    const now = new Date().toISOString();

    return data.jobs.slice(0, maxJobs).map((gj): Job => {
      const desc = gj.content ? stripHtml(gj.content) : "";
      const locationStr = gj.location?.name ?? "";
      const skills = extractSkills(desc);

      return {
        id: `greenhouse:${company.slug}:${gj.id}`,
        company: company.name,
        title: gj.title,
        location: locationStr || "Unknown",
        country: inferCountry(locationStr),
        salary: null,
        workMode: inferWorkMode(locationStr, desc),
        tier: company.tier,
        matchScore: computeMatchScore(skills),
        skills,
        postedAt: gj.updated_at ?? now,
        source: "greenhouse",
        url: gj.absolute_url,
        jdExcerpt: parseExcerpt(desc),
        tagline: parseTagline(desc),
        discoveredAt: now,
      };
    });
  } catch {
    clearTimeout(timer);
    return [];
  }
}
