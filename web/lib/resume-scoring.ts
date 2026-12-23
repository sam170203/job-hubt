import type { Job, Resume, ResumeMatch } from "./types";

const STOPWORDS = new Set([
  "the", "and", "for", "with", "that", "this", "are", "was", "you", "your",
  "our", "will", "have", "has", "been", "from", "they", "their", "what",
  "about", "not", "but", "can", "all", "more", "also", "its", "how", "who",
  "any", "some", "into", "than", "when", "would", "should", "could", "may",
  "other", "over", "such", "well", "just", "use", "using", "used", "work",
  "new", "get", "set", "out", "one", "two", "like", "even", "most",
]);

function tokenize(text: string): Set<string> {
  return new Set(
    text
      .toLowerCase()
      .split(/\W+/)
      .filter((w) => w.length > 2 && !STOPWORDS.has(w))
  );
}

function computeAtsScore(resumeText: string | null, jdText: string): number | null {
  if (!resumeText || !jdText) return null;
  const jdTokens = tokenize(jdText);
  const resumeTokens = tokenize(resumeText);
  if (jdTokens.size === 0) return null;
  const matched = [...jdTokens].filter((t) => resumeTokens.has(t));
  return Math.round((matched.length / jdTokens.size) * 100);
}

export function scoreResumeAgainstJob(resume: Resume, job: Job): ResumeMatch {
  const jobSkills = job.skills.map((s) => s.toLowerCase());
  const resumeSkills = resume.extractedSkills.map((s) => s.toLowerCase());

  const matchedSkills = jobSkills.filter((s) => resumeSkills.includes(s));
  const missingSkills = jobSkills.filter((s) => !resumeSkills.includes(s));
  const score =
    jobSkills.length > 0
      ? Math.round((matchedSkills.length / jobSkills.length) * 100)
      : null;

  const atsScore = computeAtsScore(resume.extractedText, job.jdExcerpt);

  return {
    resumeId: resume.id,
    resumeName: resume.name,
    score,
    atsScore,
    matchedSkills: matchedSkills.map((s) =>
      job.skills.find((js) => js.toLowerCase() === s) ?? s
    ),
    missingSkills: missingSkills.map((s) =>
      job.skills.find((js) => js.toLowerCase() === s) ?? s
    ),
    totalJobSkills: jobSkills.length,
  };
}

export function rankResumesForJob(resumes: Resume[], job: Job): ResumeMatch[] {
  return resumes
    .map((r) => scoreResumeAgainstJob(r, job))
    .sort((a, b) => (b.score ?? -1) - (a.score ?? -1) || (b.atsScore ?? -1) - (a.atsScore ?? -1));
}

export function getBestMatch(resumes: Resume[], job: Job): ResumeMatch | null {
  if (resumes.length === 0) return null;
  const ranked = rankResumesForJob(resumes, job);
  return ranked[0] ?? null;
}
