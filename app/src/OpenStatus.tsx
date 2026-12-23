import { isOpen } from "./hours";
import type { Hours } from "./places";

export function OpenStatus({ hours, now }: { hours: Hours | null; now: Date }) {
  if (!hours) return <span className="status">Hours unknown</span>;
  return isOpen(hours, now) ? (
    <span className="status open">Open now</span>
  ) : (
    <span className="status closed">Closed</span>
  );
}
