"use client";

import { useEffect, useState } from "react";
import { Plus, Trash2, Star } from "lucide-react";
import { toast } from "sonner";
import {
  fetchSkills,
  createSkill,
  updateSkillStars,
  deleteSkill,
} from "@/lib/api-client";
import type { TrackedSkill } from "@/lib/types";

export function SkillsShell() {
  const [skills, setSkills] = useState<TrackedSkill[]>([]);
  const [loading, setLoading] = useState(true);
  const [newName, setNewName] = useState("");

  useEffect(() => {
    fetchSkills()
      .then(setSkills)
      .catch(() => toast.error("Failed to load skills"))
      .finally(() => setLoading(false));
  }, []);

  async function handleAdd() {
    const name = newName.trim();
    if (!name) return;
    try {
      const skill = await createSkill(name);
      setSkills((prev) => [...prev, skill]);
      setNewName("");
      toast.success(`Added "${name}"`);
    } catch {
      toast.error(`"${name}" already exists`);
    }
  }

  async function handleStar(skill: TrackedSkill, stars: number) {
    const updated = await updateSkillStars(skill.id, stars);
    setSkills((prev) => prev.map((s) => (s.id === skill.id ? updated : s)));
  }

  async function handleDelete(skill: TrackedSkill) {
    await deleteSkill(skill.id);
    setSkills((prev) => prev.filter((s) => s.id !== skill.id));
    toast.success(`Removed "${skill.skillName}"`);
  }

  const avg =
    skills.length > 0
      ? (skills.reduce((sum, s) => sum + s.stars, 0) / skills.length).toFixed(1)
      : "—";

  return (
    <div className="mx-auto max-w-[1000px] px-4 py-5">
      <div className="mb-6">
        <h1 className="font-mono text-lg tracking-tight text-[var(--text)]">
          <span className="text-[var(--acc)]">$</span> skill tracker
        </h1>
        <p className="font-mono text-[11px] text-[var(--text-mute)]">
          track what you&apos;re learning ·{" "}
          {skills.length} skill{skills.length !== 1 ? "s" : ""} · avg{" "}
          <span className="text-[var(--acc)]">{avg}</span>/5 ★
        </p>
      </div>

      {/* add form */}
      <div className="mb-6 flex gap-2">
        <input
          className="flex-1 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-3 py-1.5 font-mono text-xs text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]"
          placeholder="e.g. Kubernetes"
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleAdd()}
        />
        <button
          onClick={handleAdd}
          disabled={!newName.trim()}
          className="flex items-center gap-1.5 rounded-[3px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-3 py-1.5 font-mono text-xs text-[var(--text-dim)] transition-all hover:border-[var(--acc)] hover:text-[var(--acc)] disabled:opacity-40"
        >
          <Plus className="h-3.5 w-3.5" strokeWidth={1.5} />
          add
        </button>
      </div>

      {loading ? (
        <div className="font-mono text-xs text-[var(--text-mute)]">loading…</div>
      ) : skills.length === 0 ? (
        <div className="font-mono text-xs text-[var(--text-mute)]">
          no skills yet — add one above.
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          {skills.map((skill) => (
            <div
              key={skill.id}
              className="flex items-center gap-3 rounded-[3px] border border-[var(--border)] bg-[var(--bg-1)] px-3 py-2 transition-all hover:border-[var(--border-bright)]"
            >
              <span className="min-w-0 flex-1 font-mono text-sm text-[var(--text)]">
                {skill.skillName}
              </span>

              <div className="flex items-center gap-0.5">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    onClick={() => handleStar(skill, n)}
                    className="group p-0.5 transition-all hover:scale-110"
                    title={`${n}/5`}
                  >
                    <Star
                      className={`h-4 w-4 transition-all ${
                        n <= skill.stars
                          ? "fill-[var(--amber)] text-[var(--amber)]"
                          : "fill-none text-[var(--text-mute)] group-hover:text-[var(--text-dim)]"
                      }`}
                      strokeWidth={1.2}
                    />
                  </button>
                ))}
              </div>

              <span className="w-8 text-right font-mono text-[11px] text-[var(--text-mute)]">
                {skill.stars}/5
              </span>

              <button
                onClick={() => handleDelete(skill)}
                className="rounded-[2px] p-1 text-[var(--text-mute)] transition-all hover:bg-[var(--red-bg)] hover:text-[var(--red)]"
                title="Remove skill"
              >
                <Trash2 className="h-3.5 w-3.5" strokeWidth={1.5} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
