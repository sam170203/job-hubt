from __future__ import annotations

import re

REMOTE_KEYWORDS = ["remote", "anywhere", "global", "home", "virtual"]
HYBRID_KEYWORDS = ["hybrid", "flexible", "partial remote"]
ONSITE_KEYWORDS = ["onsite", "in-office", "in office", "on-site"]

SENIORITY_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"(?i)\bprincipal\b"), "principal"),
    (re.compile(r"(?i)\bstaff\b"), "staff"),
    (re.compile(r"(?i)\bsenior|sr\.?\b"), "senior"),
    (re.compile(r"(?i)\bmid.level|midlevel\b"), "mid"),
    (re.compile(r"(?i)\bjunior|jr\.?\b"), "junior"),
    (re.compile(r"(?i)\bfounding|lead|head\b"), "senior"),
]

CATEGORY_SIGNALS: dict[str, list[str]] = {
    "backend": ["backend", "server", "api", "service", "distributed", "postgres"],
    "frontend": ["frontend", "ui", "web", "react", "css", "javascript"],
    "fullstack": ["fullstack", "full.stack", "full_stack"],
    "ml": ["machine learning", "ml", "ai", "llm", "pytorch", "tensorflow", "nlp"],
    "data": ["data", "analytics", "spark", "pipeline", "etl"],
    "infra": ["infrastructure", "platform", "sre", "devops", "kubernetes", "cloud"],
    "mobile": ["mobile", "ios", "android", "swift", "kotlin"],
    "devtools": ["developer tools", "devtools", "cli", "ide", "sdk"],
    "security": ["security", "security engineer", "infosec"],
    "systems": ["systems", "kernel", "compiler", "embedded", "rust"],
}

SKILL_DICTIONARY: list[str] = [
    "Python", "TypeScript", "JavaScript", "Rust", "Go", "C++", "C", "Java",
    "Kotlin", "Swift", "Ruby", "Scala", "Haskell", "Elixir", "Zig",
    "PyTorch", "TensorFlow", "JAX", "CUDA", "Triton", "LLM", "RAG",
    "LangChain", "MLIR", "ONNX", "Transformers", "Diffusers",
    "Kubernetes", "Docker", "Terraform", "AWS", "GCP", "Azure",
    "Kafka", "Redis", "Postgres", "MySQL", "MongoDB", "Cassandra",
    "React", "Next.js", "GraphQL", "Node.js", "Vue", "Svelte",
    "Tailwind", "WebRTC", "WebAssembly", "WASM",
    "Linux", "Networking", "BGP", "TCP/IP", "V8", "WGPU",
    "Distributed Systems", "System Design", "Microservices",
    "CI/CD", "Git", "Observability", "Monitoring",
]


def strip_html(html: str | None) -> str | None:
    if not html:
        return None
    text = re.sub(r"<[^>]+>", " ", html)
    text = text.replace("&amp;", "&")
    text = text.replace("&lt;", "<")
    text = text.replace("&gt;", ">")
    text = text.replace("&nbsp;", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def classify_remote(location: str | None, workplace_type: str | None = None) -> int:
    if workplace_type:
        w = workplace_type.lower()
        if w in ("remote", "fully-remote"):
            return 2
        if w in ("hybrid", "partial-remote"):
            return 1
        if w in ("onsite", "on-site", "office"):
            return 0
    if not location:
        return -1
    loc = location.lower()
    if any(k in loc for k in REMOTE_KEYWORDS):
        return 2
    if any(k in loc for k in HYBRID_KEYWORDS):
        return 1
    if any(k in loc for k in ONSITE_KEYWORDS):
        return 0
    return 0


def extract_seniority(title: str) -> str | None:
    for pattern, level in SENIORITY_PATTERNS:
        if pattern.search(title):
            return level
    return None


def classify_category(title: str, skills: list[str]) -> str | None:
    text = f"{title} {' '.join(skills)}".lower()
    scores: dict[str, int] = {}
    for category, signals in CATEGORY_SIGNALS.items():
        score = sum(1 for s in signals if s in text)
        if score > 0:
            scores[category] = score
    if not scores:
        return None
    return max(scores, key=scores.get)


def extract_skills(description: str | None) -> list[str]:
    if not description:
        return []
    text = description.lower()
    found = []
    for skill in SKILL_DICTIONARY:
        if skill.lower() in text:
            found.append(skill)
    return list(dict.fromkeys(found))


def humanize_company(raw: str) -> str:
    raw = raw.strip()
    overrides = {
        "api": "API",
        "aws": "AWS",
        "gcp": "GCP",
        "ai": "AI",
        "ml": "ML",
        "ci/cd": "CI/CD",
        "ios": "iOS",
        "macos": "macOS",
    }
    if raw.lower() in overrides:
        return overrides[raw.lower()]
    return raw.title()
