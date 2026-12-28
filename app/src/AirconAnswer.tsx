import { LONG_DATE } from "./dates";
import type { Aircon } from "./places";

/** Whether a place has aircon, and what the answer is based on. */
export function AirconAnswer({ aircon }: { aircon: Aircon | null }) {
  return (
    <section aria-labelledby="aircon">
      <h2 id="aircon">Aircon</h2>
      {aircon ? (
        <>
          <p>
            <span className="figure">
              <strong>{aircon.answer}</strong>
              {aircon.answer === "Partial" ? " seats with and without aircon" : ""}
            </span>
            {basis(aircon)}
          </p>
          <p className="updated">Aircon last updated {LONG_DATE.format(new Date(aircon.updated))}</p>
        </>
      ) : (
        <p>Unknown</p>
      )}
    </section>
  );
}

/** What the answer is based on, by the rules in nettworth/aircon.py. */
function basis({ answer, review_count, photo_count, source }: Aircon): string {
  const evidence = [count(review_count, "review"), count(photo_count, "photo")].filter(Boolean).join(", ");
  if (source && evidence) {
    // It is too little to overrule what is usual, or disagrees with itself.
    return `${source}. ${evidence} ${review_count + photo_count === 1 ? "does" : "do"} not settle it`;
  }
  if (source) return source;
  // One piece of evidence is enough for an answer, so with any at all it is Unknown only if they disagree.
  if (answer === "Unknown") return evidence ? `${evidence}, which disagree` : "Not clear from reviews or photos";
  return evidence ? `From ${evidence}` : ""; // the owner's own answer has none
}

function count(number: number, what: string): string {
  if (number === 0) return "";
  return `${number} ${what}${number === 1 ? "" : "s"}`;
}
