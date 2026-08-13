"use client";

import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  pointerWithin,
  rectIntersection,
  useSensor,
  useSensors,
  type CollisionDetection,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { sortableKeyboardCoordinates } from "@dnd-kit/sortable";
import { useState } from "react";
import { KanbanColumn } from "./kanban-column";
import { OutcomeDrawer } from "./outcome-drawer";
import { TrackerCard } from "./tracker-card";
import { useJobs, useTrackerByStage } from "@/lib/jobs-context";
import { STAGES, type Job, type Stage } from "@/lib/types";
import { toast } from "sonner";

const combinedCollisions: CollisionDetection = (args) => {
  const pw = pointerWithin(args);
  return pw.length ? pw : rectIntersection(args);
};

export function KanbanBoard({ stageFilter }: { stageFilter: Stage | "all" }) {
  const byStage = useTrackerByStage();
  const { jobs, states, moveCardToStage } = useJobs();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [drawerJob, setDrawerJob] = useState<Job | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

  const visibleStages =
    stageFilter === "all" ? STAGES : STAGES.filter((s) => s === stageFilter);

  const activeJob = activeId ? jobs.find((j) => j.id === activeId) : null;
  const activeStage = activeId ? (states[activeId]?.stage ?? null) : null;

  function findContainer(id: string): Stage | null {
    if (id.startsWith("col:")) return id.slice(4) as Stage;
    return states[id]?.stage ?? null;
  }

  function handleDragStart(e: DragStartEvent) {
    setActiveId(String(e.active.id));
  }

  function handleDragEnd(e: DragEndEvent) {
    setActiveId(null);
    const { active, over } = e;
    if (!over) return;

    const activeIdStr = String(active.id);
    const overIdStr = String(over.id);
    const fromStage = findContainer(activeIdStr);
    const toStage = findContainer(overIdStr);
    if (!toStage) return;
    if (fromStage === toStage && activeIdStr === overIdStr) return;

    const targetCards = byStage[toStage];
    let newPosition: number | undefined;

    if (overIdStr === `col:${toStage}`) {
      newPosition = (targetCards.length + 1) * 1.0;
    } else {
      const overIdx = targetCards.findIndex((j) => j.id === overIdStr);
      if (overIdx >= 0) newPosition = overIdx + 1;
    }

    moveCardToStage(activeIdStr, toStage, newPosition);
    if (fromStage !== toStage) {
      const job = jobs.find((j) => j.id === activeIdStr);
      if (job) toast.success(`${job.company} → ${toStage}`);
    }
  }

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={combinedCollisions}
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
    >
      <div className="overflow-x-auto pb-2">
        <div className="flex min-w-fit gap-2 px-1 py-1">
          {visibleStages.map((s) => (
            <KanbanColumn
              key={s}
              stage={s}
              jobs={byStage[s]}
              onCardClick={(j) => setDrawerJob(j)}
            />
          ))}
        </div>
      </div>

      <DragOverlay
        dropAnimation={{ duration: 160, easing: "cubic-bezier(.2,.8,.2,1)" }}
      >
        {activeJob && activeStage ? (
          <TrackerCard job={activeJob} stage={activeStage} isOverlay />
        ) : null}
      </DragOverlay>

      <OutcomeDrawer
        job={drawerJob}
        open={drawerJob !== null}
        onOpenChange={(o) => { if (!o) setDrawerJob(null); }}
      />
    </DndContext>
  );
}
