import type { CompanyTier } from "@/lib/types";

export interface CompanyConfig {
  name: string;
  slug: string; // ATS board identifier
  ats: "greenhouse" | "lever";
  tier: CompanyTier;
}

// Curated list of top tech companies with known ATS boards.
// Failed requests (404 / timeout) are silently skipped — safe to be liberal here.
export const TRACKED_COMPANIES: CompanyConfig[] = [
  // ── Greenhouse ──────────────────────────────────────────────────────────
  { name: "Anthropic",    slug: "anthropic",     ats: "greenhouse", tier: "scaleup" },
  { name: "OpenAI",       slug: "openai",         ats: "greenhouse", tier: "scaleup" },
  { name: "Stripe",       slug: "stripe",         ats: "greenhouse", tier: "scaleup" },
  { name: "Figma",        slug: "figma",          ats: "greenhouse", tier: "scaleup" },
  { name: "Notion",       slug: "notion",         ats: "greenhouse", tier: "startup" },
  { name: "Cloudflare",   slug: "cloudflare",     ats: "greenhouse", tier: "mnc"     },
  { name: "Ramp",         slug: "ramp",           ats: "greenhouse", tier: "startup" },
  { name: "Mercury",      slug: "mercury",        ats: "greenhouse", tier: "startup" },
  { name: "Airtable",     slug: "airtable",       ats: "greenhouse", tier: "scaleup" },
  { name: "Scale AI",     slug: "scaleai",        ats: "greenhouse", tier: "scaleup" },
  { name: "Datadog",      slug: "datadoghq",      ats: "greenhouse", tier: "mnc"     },
  { name: "Perplexity",   slug: "perplexityai",   ats: "greenhouse", tier: "startup" },
  { name: "Cohere",       slug: "cohere",         ats: "greenhouse", tier: "startup" },
  { name: "Databricks",   slug: "databricks",     ats: "greenhouse", tier: "scaleup" },
  { name: "Snowflake",    slug: "snowflake",      ats: "greenhouse", tier: "mnc"     },
  { name: "Retool",       slug: "retool",         ats: "greenhouse", tier: "startup" },
  { name: "Vanta",        slug: "vanta",          ats: "greenhouse", tier: "startup" },
  { name: "Rippling",     slug: "rippling",       ats: "greenhouse", tier: "scaleup" },
  { name: "Brex",         slug: "brex",           ats: "greenhouse", tier: "scaleup" },
  { name: "Weights & Biases", slug: "wandb",      ats: "greenhouse", tier: "startup" },
  // ── Lever ────────────────────────────────────────────────────────────────
  { name: "Warp",         slug: "warp",           ats: "lever",      tier: "startup" },
  { name: "Linear",       slug: "linear",         ats: "lever",      tier: "startup" },
  { name: "Vercel",       slug: "vercel",         ats: "lever",      tier: "startup" },
  { name: "Loom",         slug: "loom",           ats: "lever",      tier: "startup" },
  { name: "Fly.io",       slug: "fly",            ats: "lever",      tier: "startup" },
];
