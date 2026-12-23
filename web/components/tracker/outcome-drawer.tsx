"use client";

import { useCallback, useState } from "react";
import { Sheet, SheetContent } from "@/components/ui/sheet";
import { useJobs } from "@/lib/jobs-context";
import {
  EMPTY_OUTCOME,
  REJECTION_REASONS,
  ROUND_TYPES,
  STAGE_META,
  STAGES,
  type Job,
  type JobState,
  type OutcomeData,
  type OutcomeRound,
  type Stage,
} from "@/lib/types";
import { ArrowUpRight, Trash2 } from "lucide-react";
import { useDraftDialog } from "@/components/today/draft-dialog";
import { createReminder } from "@/lib/api-client";
import { errorMessage } from "@/lib/http";
import { formatWhen, isoToLocalInput, localInputToIso } from "@/lib/snooze";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

interface Props {
  job: Job | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function OutcomeDrawer({ job, open, onOpenChange }: Props) {
  const { states } = useJobs();
  const state = job ? states[job.id] : undefined;
  if (!job || !state) return null;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        showCloseButton={true}
        className="w-[400px] border-l border-[var(--border)] bg-[var(--bg)] p-0 sm:max-w-[400px]"
      >
        <DrawerBody
          key={job.id}
          job={job}
          state={state}
          onClose={() => onOpenChange(false)}
        />
      </SheetContent>
    </Sheet>
  );
}

// ── Helpers ────────────────────────────────────────────────────────────────

const STAGE_BADGE: Record<Stage, string> = {
  Interested: "text-[var(--cyan)]  border-[rgba(103,232,249,.3)]  bg-[rgba(103,232,249,.05)]",
  Applied:    "text-[var(--acc)]   border-[rgba(74,222,128,.3)]   bg-[rgba(74,222,128,.05)]",
  OA:         "text-[var(--amber)] border-[rgba(245,217,124,.3)]  bg-[rgba(245,217,124,.04)]",
  Interview:  "text-[var(--amber)] border-[rgba(245,217,124,.35)] bg-[rgba(245,217,124,.05)]",
  HR:         "text-[var(--amber)] border-[rgba(245,217,124,.3)]  bg-[rgba(245,217,124,.04)]",
  Offer:      "text-[var(--acc)]   border-[rgba(74,222,128,.4)]   bg-[rgba(74,222,128,.07)]",
  Rejected:   "text-[var(--red)]   border-[rgba(248,113,113,.3)]  bg-[rgba(248,113,113,.04)]",
};

function StageBadge({ stage }: { stage: Stage }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-[2px] border px-1.5 py-px font-mono text-[10px]",
        STAGE_BADGE[stage],
      )}
    >
      <span className="text-[9px] opacity-70">{STAGE_META[stage].glyph}</span>
      {stage}
    </span>
  );
}

function Section({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="mb-2 font-mono text-[9.5px] uppercase tracking-[0.14em] text-[var(--text-mute)]">
        <span className="text-[var(--text-dim)]">{"//"}</span> {label}
      </div>
      {children}
    </div>
  );
}

function DateField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block font-mono text-[10px] text-[var(--text-mute)]">
      {label}
      <input
        type="datetime-local"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] [color-scheme:dark] outline-none focus:border-[var(--acc)]/40"
      />
    </label>
  );
}

// ── Email and reminders, for every stage ───────────────────────────────────

const SMALL_BUTTON =
  "rounded-[2px] border border-[var(--border-bright)] px-2 py-1 font-mono text-[10px] text-[var(--text-dim)] transition-colors hover:bg-[var(--bg-2)] hover:text-[var(--text)] disabled:cursor-not-allowed disabled:opacity-40";

function NextSteps({ job, stage }: { job: Job; stage: Stage }) {
  const { openFor, dialog } = useDraftDialog();
  const { noteChange } = useJobs();
  const [note, setNote] = useState("");
  const [when, setWhen] = useState("");
  const dueAt = localInputToIso(when);

  async function addReminder() {
    if (!dueAt) return;
    try {
      await createReminder(job.id, dueAt, note.trim());
      toast.success(`Reminder set for ${formatWhen(dueAt)}`);
      setNote("");
      setWhen("");
      noteChange();
    } catch (err) {
      toast.error(errorMessage(err));
    }
  }

  return (
    <div className="mt-6 space-y-4 border-t border-[var(--border)] pt-4">
      <Section label="Write an email">
        <div className="flex flex-wrap gap-1.5">
          {stage === "Applied" && (
            <button onClick={() => openFor(job.id, "follow_up_1")} className={SMALL_BUTTON}>
              follow-up
            </button>
          )}
          {stage !== "Interested" && stage !== "Rejected" && (
            <button onClick={() => openFor(job.id, "scheduling")} className={SMALL_BUTTON}>
              scheduling
            </button>
          )}
          <button onClick={() => openFor(job.id, "outreach")} className={SMALL_BUTTON}>
            introduction
          </button>
        </div>
      </Section>
      <Section label="Remind me">
        <div className="space-y-2">
          <input
            value={note}
            onChange={(e) => setNote(e.target.value)}
            maxLength={500}
            aria-label="Reminder text"
            placeholder="What should we remind you about?"
            className="w-full rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/40"
          />
          <DateField label="When" value={when} onChange={setWhen} />
          <button disabled={!note.trim() || !dueAt} onClick={addReminder} className={SMALL_BUTTON}>
            add reminder
          </button>
        </div>
      </Section>
      {dialog}
    </div>
  );
}

// ── Stage move buttons ─────────────────────────────────────────────────────

const TONE: Record<string, string> = {
  cyan:  "text-[var(--cyan)]  border-[rgba(103,232,249,.25)] hover:bg-[rgba(103,232,249,.08)]",
  acc:   "text-[var(--acc)]   border-[rgba(74,222,128,.25)]  hover:bg-[rgba(74,222,128,.08)]",
  amber: "text-[var(--amber)] border-[rgba(245,217,124,.2)]  hover:bg-[rgba(245,217,124,.07)]",
  red:   "text-[var(--red)]   border-[rgba(248,113,113,.2)]  hover:bg-[rgba(248,113,113,.07)]",
};

function StageButtons({ currentStage, onMove }: { currentStage: Stage; onMove: (s: Stage) => void }) {
  return (
    <Section label="Move to stage">
      <div className="flex flex-wrap gap-1.5">
        {STAGES.filter((s) => s !== currentStage).map((s) => (
          <button
            key={s}
            onClick={() => onMove(s)}
            className={cn(
              "flex items-center gap-1 rounded-[2px] border px-2 py-1 font-mono text-[10px] transition-colors",
              TONE[STAGE_META[s].color] ?? "text-[var(--text-dim)] border-[var(--border-bright)] hover:bg-[var(--bg-2)]",
            )}
          >
            <span className="opacity-60">{STAGE_META[s].glyph}</span>
            {s}
          </button>
        ))}
      </div>
    </Section>
  );
}

// ── Rejection form ─────────────────────────────────────────────────────────

function RejectionForm({ outcome, onSave }: { outcome: OutcomeData; onSave: (p: Partial<OutcomeData>) => void }) {
  const [rejType, setRejType] = useState(outcome.rejectionType);
  const [rejNote, setRejNote] = useState(outcome.rejectionNote);
  const [missing, setMissing] = useState(outcome.missingSkills);

  return (
    <div className="space-y-4">
      <Section label="Why rejected">
        <div className="grid grid-cols-2 gap-1.5">
          {REJECTION_REASONS.map((r) => (
            <button
              key={r.value}
              onClick={() => setRejType(rejType === r.value ? "" : r.value)}
              className={cn(
                "rounded-[2px] border px-2 py-1.5 text-left font-mono text-[10px] transition-colors",
                rejType === r.value
                  ? "border-[var(--red)]/50 bg-[rgba(248,113,113,.08)] text-[var(--red)]"
                  : "border-[var(--border-bright)] text-[var(--text-dim)] hover:bg-[var(--bg-2)]",
              )}
            >
              {r.label}
            </button>
          ))}
        </div>
      </Section>

      <Section label="Missing skills (optional)">
        <input
          value={missing}
          onChange={(e) => setMissing(e.target.value)}
          placeholder="e.g. Rust, CUDA, distributed systems"
          className="w-full rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/40"
        />
      </Section>

      <Section label="Notes (optional)">
        <textarea
          value={rejNote}
          onChange={(e) => setRejNote(e.target.value)}
          placeholder="Recruiter feedback, self-reflection…"
          rows={3}
          className="w-full resize-none rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/40"
        />
      </Section>

      <button
        onClick={() => {
          onSave({ rejectionType: rejType, rejectionNote: rejNote, missingSkills: missing });
        }}
        className="w-full rounded-[2px] border border-[rgba(74,222,128,.3)] bg-[rgba(74,222,128,.06)] px-3 py-2 font-mono text-[10.5px] text-[var(--acc)] transition-colors hover:bg-[rgba(74,222,128,.12)]"
      >
        save
      </button>
    </div>
  );
}

// ── Interview form ─────────────────────────────────────────────────────────

const OUTCOME_OPTS: { value: OutcomeRound["outcome"]; label: string; active: string }[] = [
  { value: "pending", label: "pending", active: "border-[var(--border-bright)] text-[var(--text-dim)] bg-[var(--bg-2)]" },
  { value: "passed",  label: "passed",  active: "border-[rgba(74,222,128,.4)]  text-[var(--acc)]   bg-[rgba(74,222,128,.06)]" },
  { value: "failed",  label: "failed",  active: "border-[rgba(248,113,113,.4)] text-[var(--red)]   bg-[rgba(248,113,113,.06)]" },
];

function InterviewForm({
  outcome,
  onSave,
  onMarkRejected,
  onGotOffer,
}: {
  outcome: OutcomeData;
  onSave: (p: Partial<OutcomeData>) => void;
  onMarkRejected: () => void;
  onGotOffer: () => void;
}) {
  const [roundType, setRoundType] = useState("");
  const [topics, setTopics] = useState("");
  const [rating, setRating] = useState(0);
  const [when, setWhen] = useState("");
  const [roundOutcome, setRoundOutcome] = useState<OutcomeRound["outcome"]>("pending");

  const addRound = useCallback(() => {
    if (!roundType) return;
    const round: OutcomeRound = {
      id: String(Date.now()),
      roundType,
      topics,
      selfRating: rating,
      outcome: roundOutcome,
      recordedAt: new Date().toISOString(),
      scheduledAt: localInputToIso(when),
    };
    onSave({ rounds: [...outcome.rounds, round] });
    setRoundType("");
    setTopics("");
    setWhen("");
    setRating(0);
    setRoundOutcome("pending");
  }, [roundType, topics, rating, when, roundOutcome, outcome.rounds, onSave]);

  const deleteRound = useCallback(
    (id: string) => onSave({ rounds: outcome.rounds.filter((r) => r.id !== id) }),
    [outcome.rounds, onSave],
  );

  return (
    <div className="space-y-4">
      {outcome.rounds.length > 0 && (
        <Section label={`rounds (${outcome.rounds.length})`}>
          <div className="space-y-1.5">
            {outcome.rounds.map((r) => (
              <div
                key={r.id}
                className="flex items-center justify-between gap-2 rounded-[2px] border border-[var(--border)] bg-[var(--bg-1)] px-2.5 py-1.5"
              >
                <div className="flex items-center gap-2 font-mono text-[10px]">
                  <span className="text-[var(--text)]">{r.roundType}</span>
                  {r.scheduledAt && (
                    <span className="text-[var(--amber)]">· {formatWhen(r.scheduledAt)}</span>
                  )}
                  {r.topics && <span className="text-[var(--text-mute)]">· {r.topics}</span>}
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <span
                    className={cn(
                      "rounded-[2px] border px-1.5 py-px font-mono text-[9px]",
                      r.outcome === "passed"
                        ? "border-[rgba(74,222,128,.4)] text-[var(--acc)]"
                        : r.outcome === "failed"
                          ? "border-[rgba(248,113,113,.4)] text-[var(--red)]"
                          : "border-[var(--border-bright)] text-[var(--text-mute)]",
                    )}
                  >
                    {r.outcome}
                  </span>
                  {r.selfRating > 0 && (
                    <span className="font-mono text-[9px] text-[var(--text-mute)]">{r.selfRating}/5</span>
                  )}
                  <button
                    onClick={() => deleteRound(r.id)}
                    className="text-[var(--text-mute)] transition-colors hover:text-[var(--red)]"
                  >
                    <Trash2 className="h-2.5 w-2.5" strokeWidth={1.5} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Section>
      )}

      <Section label="Add round">
        <div className="space-y-2">
          <select
            value={roundType}
            onChange={(e) => setRoundType(e.target.value)}
            className="w-full rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] outline-none focus:border-[var(--acc)]/40"
          >
            <option value="">Round type…</option>
            {ROUND_TYPES.map((rt) => (
              <option key={rt.value} value={rt.label}>{rt.label}</option>
            ))}
          </select>

          <DateField label="When (we remind you a day before)" value={when} onChange={setWhen} />

          <input
            value={topics}
            onChange={(e) => setTopics(e.target.value)}
            placeholder="Topics covered (optional)"
            className="w-full rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/40"
          />

          <div className="flex items-center gap-2">
            <div className="flex gap-1">
              {OUTCOME_OPTS.map((opt) => (
                <button
                  key={opt.value}
                  onClick={() => setRoundOutcome(opt.value)}
                  className={cn(
                    "rounded-[2px] border px-2 py-1 font-mono text-[9.5px] transition-colors",
                    roundOutcome === opt.value
                      ? opt.active
                      : "border-[var(--border-bright)] text-[var(--text-mute)] hover:text-[var(--text-dim)]",
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
            <div className="ml-auto flex items-center gap-1">
              <span className="font-mono text-[9px] text-[var(--text-mute)]">self:</span>
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  onClick={() => setRating(rating === n ? 0 : n)}
                  className={cn(
                    "h-5 w-5 rounded-[2px] border font-mono text-[9px] transition-colors",
                    rating >= n
                      ? "border-[var(--acc)]/50 bg-[rgba(74,222,128,.1)] text-[var(--acc)]"
                      : "border-[var(--border-bright)] text-[var(--text-mute)]",
                  )}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>

          <button
            disabled={!roundType}
            onClick={addRound}
            className="w-full rounded-[2px] border border-[rgba(74,222,128,.25)] bg-[rgba(74,222,128,.06)] px-3 py-1.5 font-mono text-[10.5px] text-[var(--acc)] transition-colors hover:bg-[rgba(74,222,128,.12)] disabled:cursor-not-allowed disabled:opacity-30"
          >
            + add round
          </button>
        </div>
      </Section>

      <Section label="Outcome">
        <div className="flex gap-2">
          <button
            onClick={onGotOffer}
            className="flex-1 rounded-[2px] border border-[rgba(74,222,128,.25)] bg-[rgba(74,222,128,.04)] px-3 py-1.5 font-mono text-[10px] text-[var(--acc)] transition-colors hover:bg-[rgba(74,222,128,.1)]"
          >
            ★ got offer
          </button>
          <button
            onClick={onMarkRejected}
            className="flex-1 rounded-[2px] border border-[rgba(248,113,113,.2)] bg-[rgba(248,113,113,.03)] px-3 py-1.5 font-mono text-[10px] text-[var(--red)] transition-colors hover:bg-[rgba(248,113,113,.08)]"
          >
            × rejected
          </button>
        </div>
      </Section>
    </div>
  );
}

// ── Offer form ─────────────────────────────────────────────────────────────

function OfferForm({
  outcome,
  onSave,
  onClose,
}: {
  outcome: OutcomeData;
  onSave: (p: Partial<OutcomeData>) => void;
  onClose: () => void;
}) {
  const [base, setBase] = useState(outcome.offerBase?.toString() ?? "");
  const [bonus, setBonus] = useState(outcome.offerBonus);
  const [equity, setEquity] = useState(outcome.offerEquity);
  const [equityType, setEquityType] = useState(outcome.offerEquityType);
  const [deadline, setDeadline] = useState(isoToLocalInput(outcome.offerDeadline));

  const details = useCallback(
    (): Partial<OutcomeData> => ({
      offerBase: base ? Number(base) : null,
      offerBonus: bonus,
      offerEquity: equity,
      offerEquityType: equityType,
      offerDeadline: localInputToIso(deadline),
    }),
    [base, bonus, equity, equityType, deadline],
  );

  const decide = useCallback(
    (decision: "accepted" | "declined") => {
      onSave({ ...details(), offerDecision: decision });
      onClose();
    },
    [onSave, onClose, details],
  );

  return (
    <div className="space-y-4">
      {outcome.offerDecision && (
        <div
          className={cn(
            "rounded-[2px] border px-3 py-2 font-mono text-[10.5px]",
            outcome.offerDecision === "accepted"
              ? "border-[rgba(74,222,128,.3)] bg-[rgba(74,222,128,.06)] text-[var(--acc)]"
              : "border-[rgba(248,113,113,.3)] bg-[rgba(248,113,113,.05)] text-[var(--red)]",
          )}
        >
          {outcome.offerDecision === "accepted" ? "★ offer accepted" : "× offer declined"}
        </div>
      )}

      <Section label="Compensation">
        <div className="grid grid-cols-2 gap-2">
          {[
            { label: "Base / yr", value: base, set: setBase, type: "number", placeholder: "120000" },
            { label: "Bonus", value: bonus, set: setBonus, type: "text", placeholder: "10% or $15k" },
            { label: "Equity", value: equity, set: setEquity, type: "text", placeholder: "0.05% RSU, 4yr" },
          ].map(({ label, value, set, type, placeholder }) => (
            <div key={label}>
              <label className="mb-1 block font-mono text-[9px] uppercase tracking-[0.1em] text-[var(--text-mute)]">
                {label}
              </label>
              <input
                value={value}
                onChange={(e) => set(e.target.value)}
                type={type}
                placeholder={placeholder}
                className="w-full rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] outline-none placeholder:text-[var(--text-mute)] focus:border-[var(--acc)]/40"
              />
            </div>
          ))}
          <div>
            <label className="mb-1 block font-mono text-[9px] uppercase tracking-[0.1em] text-[var(--text-mute)]">
              Type
            </label>
            <select
              value={equityType}
              onChange={(e) => setEquityType(e.target.value)}
              className="w-full rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-1)] px-2 py-1.5 font-mono text-[10.5px] text-[var(--text)] outline-none focus:border-[var(--acc)]/40"
            >
              <option value="">—</option>
              <option value="rsu">RSU</option>
              <option value="option">Options</option>
              <option value="cash">Cash equiv</option>
            </select>
          </div>
        </div>
      </Section>

      <DateField
        label="Decide by (we remind you two days before)"
        value={deadline}
        onChange={setDeadline}
      />
      <button onClick={() => onSave(details())} className={cn(SMALL_BUTTON, "w-full py-1.5")}>
        save offer details
      </button>

      <Section label="Decision">
        <div className="flex gap-2">
          <button
            onClick={() => decide("accepted")}
            className="flex-1 rounded-[2px] border border-[rgba(74,222,128,.3)] bg-[rgba(74,222,128,.06)] px-3 py-2 font-mono text-[10.5px] text-[var(--acc)] transition-colors hover:bg-[rgba(74,222,128,.12)]"
          >
            ✓ accept
          </button>
          <button
            onClick={() => decide("declined")}
            className="flex-1 rounded-[2px] border border-[rgba(248,113,113,.2)] bg-[rgba(248,113,113,.03)] px-3 py-2 font-mono text-[10.5px] text-[var(--red)] transition-colors hover:bg-[rgba(248,113,113,.08)]"
          >
            × decline
          </button>
        </div>
      </Section>
    </div>
  );
}

// ── Main body ──────────────────────────────────────────────────────────────

function DrawerBody({ job, state, onClose }: { job: Job; state: JobState; onClose: () => void }) {
  const { updateOutcome, moveCardToStage } = useJobs();
  const stage = state.stage ?? "Interested";
  const outcome = state.outcome ?? EMPTY_OUTCOME;

  const save = useCallback(
    async (patch: Partial<OutcomeData>) => {
      if (await updateOutcome(job.id, { ...outcome, ...patch })) toast.success("Saved");
    },
    [job.id, updateOutcome, outcome],
  );

  const moveTo = useCallback(
    (s: Stage) => { moveCardToStage(job.id, s); onClose(); },
    [job.id, moveCardToStage, onClose],
  );

  const isOutcomeStage = stage === "Rejected" || stage === "Interview" || stage === "HR" || stage === "Offer";

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="shrink-0 border-b border-[var(--border)] px-4 py-3.5">
        <div className="mb-1.5 flex items-center gap-2">
          <StageBadge stage={stage} />
          {state.resumeVersion && (
            <span className="rounded-[2px] border border-[var(--border-bright)] bg-[var(--bg-2)] px-1.5 py-px font-mono text-[9px] text-[var(--text-mute)]">
              {state.resumeVersion}
            </span>
          )}
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            className="mr-8 ml-auto flex items-center gap-1 font-mono text-[10px] text-[var(--text-dim)] hover:text-[var(--acc)]"
          >
            jd <ArrowUpRight className="h-2.5 w-2.5" strokeWidth={1.5} />
          </a>
        </div>
        <h2 className="font-mono text-[14px] font-medium text-[var(--cyan)]">{job.company}</h2>
        <p className="mt-0.5 font-mono text-[11.5px] text-[var(--text-dim)]">{job.title}</p>
        {state.appliedAt && (
          <p className="mt-1 font-mono text-[9.5px] text-[var(--text-mute)]">
            applied{" "}
            {new Date(state.appliedAt).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
          </p>
        )}
      </div>

      {/* Stage-aware body */}
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
        {stage === "Rejected" && <RejectionForm outcome={outcome} onSave={save} />}

        {(stage === "Interview" || stage === "HR") && (
          <InterviewForm
            outcome={outcome}
            onSave={save}
            onMarkRejected={() => moveTo("Rejected")}
            onGotOffer={() => moveTo("Offer")}
          />
        )}

        {stage === "Offer" && <OfferForm outcome={outcome} onSave={save} onClose={onClose} />}

        {!isOutcomeStage && <StageButtons currentStage={stage} onMove={moveTo} />}
        <NextSteps job={job} stage={stage} />
      </div>

      {/* Footer */}
      <div className="shrink-0 border-t border-[var(--border)] px-4 py-2 font-mono text-[9.5px] text-[var(--text-mute)]">
        <kbd className="rounded-[2px] border border-[var(--border)] px-1 py-px text-[var(--acc)]/70">esc</kbd>{" "}
        close
      </div>
    </div>
  );
}
