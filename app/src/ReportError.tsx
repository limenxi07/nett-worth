import type { Place } from "./places";

// The owner's Google Form. Its pre-filled link has PLACE as the answer to "Which place?".
const FORM = "https://docs.google.com/forms/d/e/NOT-MADE-YET/viewform?usp=pp_url&entry.0=PLACE";

/** Opens the form with the place filled in. The ID is what `overrides.yaml` needs. */
export function ReportError({ place }: { place: Place }) {
  const form = FORM.replace("PLACE", () => encodeURIComponent(`${place.name} (${place.id})`));
  return (
    <a className="report" href={form} target="_blank" rel="noopener noreferrer">
      Report an error
    </a>
  );
}
