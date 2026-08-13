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

interface LeverList {
  text: string;
  content: string;
}

interface LeverPosting {
  id: string;
  text: string; // job title
  createdAt: number; // Unix ms
  hostedUrl: string;
  categories: {
    location?: string;
    team?: string;
    commitment?: string;
  };
  description: string; // HTML
  lists?: LeverList[];
  additional?: string;
}

export async function fetchLeverJobs(
  company: CompanyConfig,
  maxJobs = 25,
): Promise<Job[]> {
  const url = `https://api.lever.co/v0/postings/${company.slug}?mode=json&limit=${maxJobs}`;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 9000);

  try {
    const res = await fetch(url, {
      signal: ctrl.signal,
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    clearTimeout(timer);
    if (!res.ok) return [];

    const data: LeverPosting[] = await res.json();
    if (!Array.isArray(data)) return [];

    const now = new Date().toISOString();

    return data.slice(0, maxJobs).map((lp): Job => {
      const rawHtml = [
        lp.description ?? "",
        ...(lp.lists?.map((l) => l.content) ?? []),
        lp.additional ?? "",
      ].join(" ");
      const desc = stripHtml(rawHtml);
      const locationStr = lp.categories?.location ?? "";
      const skills = extractSkills(desc);
      const postedAt = lp.createdAt
        ? new Date(lp.createdAt).toISOString()
        : now;

      return {
        id: `lever:${company.slug}:${lp.id}`,
        company: company.name,
        title: lp.text,
        location: locationStr || "Unknown",
        country: inferCountry(locationStr),
        salary: null,
        workMode: inferWorkMode(locationStr, desc),
        tier: company.tier,
        matchScore: computeMatchScore(skills),
        skills,
        postedAt,
        source: "lever",
        url: lp.hostedUrl,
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
