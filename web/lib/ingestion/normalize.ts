import type { WorkMode } from "@/lib/types";

// ── HTML stripping ────────────────────────────────────────────────────────

export function stripHtml(html: string): string {
  return html
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/p>/gi, "\n")
    .replace(/<\/li>/gi, "\n")
    .replace(/<\/h[1-6]>/gi, "\n")
    .replace(/<[^>]+>/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&nbsp;/g, " ")
    .replace(/&#\d+;/g, " ")
    .replace(/&[a-z]+;/gi, " ")
    .replace(/[ \t]+/g, " ")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

// ── Skill extraction ──────────────────────────────────────────────────────

// Canonical skill terms (lowercase). Ordered longest-first so substring matches are correct.
const SKILL_VOCAB: string[] = [
  "machine learning", "deep learning", "computer vision",
  "distributed systems", "natural language processing",
  "large language models", "reinforcement learning",
  "zero trust", "fine-tuning",
  "github actions", "vector database",
  "typescript", "javascript", "python", "golang", "kotlin", "swift",
  "rust", "scala", "ruby", "java", "c\\+\\+",
  "react", "next.js", "vue.js", "angular", "svelte",
  "node.js", "express", "fastapi", "django", "flask",
  "postgresql", "mysql", "sqlite", "mongodb", "redis",
  "elasticsearch", "clickhouse", "bigquery",
  "graphql", "grpc", "websockets", "rest api",
  "docker", "kubernetes", "terraform", "ansible",
  "aws", "gcp", "azure", "cloudflare workers",
  "pytorch", "tensorflow", "jax", "transformers",
  "langchain", "llamaindex", "openai api",
  "llm", "rag", "embedding",
  "kafka", "rabbitmq", "celery", "airflow",
  "linux", "bash", "git",
  "sql", "nosql",
  "ci/cd", "devops", "mlops",
  "security", "oauth", "jwt",
  "llama", "rlhf",
  "pinecone", "weaviate", "qdrant",
];

// Regex list built once
const SKILL_PATTERNS = SKILL_VOCAB.map((term) => ({
  label: term.replace("\\+\\+", "++"),
  re: new RegExp(`\\b${term}\\b`, "i"),
}));

export function extractSkills(text: string): string[] {
  const found: string[] = [];
  for (const { label, re } of SKILL_PATTERNS) {
    if (re.test(text)) found.push(label);
    if (found.length >= 14) break;
  }
  return found;
}

// ── Work mode inference ───────────────────────────────────────────────────

export function inferWorkMode(location: string, description: string): WorkMode {
  const haystack = `${location} ${description.slice(0, 800)}`.toLowerCase();
  const hasRemote = /\bremote\b/.test(haystack);
  const hasHybrid = /\bhybrid\b/.test(haystack);
  const hasOnsite = /\bin.office\b|\bon.?site\b|\bin.person\b/.test(haystack);

  if (hasRemote && (hasHybrid || hasOnsite)) return "hybrid";
  if (hasRemote) return "remote";
  if (hasHybrid) return "hybrid";
  return "onsite";
}

// ── Country inference ─────────────────────────────────────────────────────

export function inferCountry(location: string): string {
  const l = location.toLowerCase();
  if (/united kingdom|uk\b|london|manchester|edinburgh/.test(l)) return "GB";
  if (/canada|toronto|vancouver|montreal/.test(l)) return "CA";
  if (/germany|berlin|munich/.test(l)) return "DE";
  if (/india|bangalore|bengaluru|hyderabad|pune/.test(l)) return "IN";
  if (/australia|sydney|melbourne/.test(l)) return "AU";
  return "US";
}

// ── Text helpers ──────────────────────────────────────────────────────────

export function parseTagline(plainText: string): string {
  const sentences = plainText
    .replace(/\n/g, " ")
    .split(/(?<=[.!?])\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 20 && s.length < 140 && !/^(about|we are|join)/i.test(s));

  return (sentences[0] ?? plainText.slice(0, 100)).slice(0, 110);
}

export function parseExcerpt(plainText: string, maxLen = 300): string {
  return plainText.replace(/\s+/g, " ").trim().slice(0, maxLen);
}

// ── Match scoring ─────────────────────────────────────────────────────────

// Default user skill profile — will be configurable in Phase 2.
const USER_SKILLS = new Set([
  "typescript", "python", "react", "node.js", "next.js",
  "postgresql", "redis", "docker", "aws", "gcp",
  "fastapi", "llm", "pytorch", "distributed systems",
  "graphql", "sql", "rust", "golang", "kubernetes",
]);

export function computeMatchScore(jobSkills: string[]): number {
  if (jobSkills.length === 0) return 0.62 + Math.random() * 0.12;
  const jobSet = new Set(jobSkills.map((s) => s.toLowerCase()));
  let matched = 0;
  for (const s of jobSet) {
    if (USER_SKILLS.has(s)) matched++;
  }
  const raw = matched / Math.max(jobSet.size, USER_SKILLS.size);
  // Map to realistic 0.55–0.97 range and add tiny jitter for variety
  const score = 0.45 + raw * 0.55 + (Math.random() - 0.5) * 0.04;
  return Math.min(0.97, Math.max(0.52, score));
}

// ── Deduplication key ────────────────────────────────────────────────────

export function jobKey(company: string, title: string): string {
  const norm = (s: string) =>
    s.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 60);
  return `${norm(company)}:${norm(title)}`;
}
