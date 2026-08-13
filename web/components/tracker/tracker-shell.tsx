"use client";

import { useState } from "react";
import { useJobs } from "@/lib/jobs-context";
import { KanbanBoard } from "./kanban-board";
import { TableView } from "./table-view";
import { TrackerToolbar, type TrackerView } from "./tracker-toolbar";
import type { Stage } from "@/lib/types";

export function TrackerShell() {
  const { jobs, states } = useJobs();
  const [view, setView] = useState<TrackerView>("kanban");
  const [stageFilter, setStageFilter] = useState<Stage | "all">("all");

  // total active applications (any stage)
  const totalCount = jobs.filter((j) => states[j.id]?.stage).length;

  return (
    <div className="flex flex-col">
      <TrackerToolbar
        view={view}
        onView={setView}
        stageFilter={stageFilter}
        onStageFilter={setStageFilter}
        totalCount={totalCount}
      />

      <div className="px-4 py-4">
        {view === "kanban" ? (
          <KanbanBoard stageFilter={stageFilter} />
        ) : (
          <TableView stageFilter={stageFilter} />
        )}
      </div>
    </div>
  );
}
