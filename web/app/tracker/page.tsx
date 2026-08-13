import { TrackerShell } from "@/components/tracker/tracker-shell";

export const metadata = { title: "tracker · JobOS" };

export default function TrackerPage() {
  return (
    <div className="mx-auto max-w-[1600px]">
      <TrackerShell />
    </div>
  );
}
