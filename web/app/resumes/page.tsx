import { ResumeShell } from "@/components/resumes/resume-shell";

export const metadata = { title: "resumes · JobOS" };

export default function ResumesPage() {
  return (
    <div className="mx-auto flex h-[calc(100vh-var(--top-nav-h)-var(--status-bar-h))] max-w-[1600px]">
      <ResumeShell />
    </div>
  );
}
