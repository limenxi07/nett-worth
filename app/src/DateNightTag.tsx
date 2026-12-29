import type { Place } from "./places";

/** The date night tag and what it is based on. Shows nothing for a place that has no tag. */
export function DateNightTag({ date_night }: Pick<Place, "date_night">) {
  if (!date_night) return null;
  return (
    <span className="date-night">
      <strong>Date night</strong> Based on what reviews say
    </span>
  );
}
