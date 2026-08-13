"use client";

import { useCallback, useEffect, useState } from "react";
import { deleteResume, fetchResumes, patchResume, uploadResume } from "@/lib/api-client";
import type { Resume } from "@/lib/types";

export function useResumes() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await fetchResumes();
      setResumes(data);
      setError(null);
    } catch {
      setError("Could not load resumes");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function loadOnMount() {
      try {
        const data = await fetchResumes();
        if (cancelled) return;
        setResumes(data);
        setError(null);
      } catch {
        if (cancelled) return;
        setError("Could not load resumes");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadOnMount();
    return () => {
      cancelled = true;
    };
  }, []);

  const upload = useCallback(
    async (
      file: File,
      meta: { name: string; version: string; tags: string[]; roleProfile?: string },
    ): Promise<Resume> => {
      const created = await uploadResume(file, meta);
      setResumes((prev) => [created, ...prev]);
      return created;
    },
    [],
  );

  const update = useCallback(
    async (
      resumeId: string,
      body: { name?: string; tags?: string[]; version?: string; roleProfile?: string },
    ): Promise<void> => {
      const updated = await patchResume(resumeId, body);
      setResumes((prev) => prev.map((r) => (r.id === resumeId ? updated : r)));
    },
    [],
  );

  const remove = useCallback(async (resumeId: string): Promise<void> => {
    await deleteResume(resumeId);
    setResumes((prev) => prev.filter((r) => r.id !== resumeId));
  }, []);

  return { resumes, loading, error, upload, update, remove, reload: load };
}
