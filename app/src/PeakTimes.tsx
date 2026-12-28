import { LONG_DATE } from "./dates";
import type { PeakTimes as Found } from "./places";

const AND = new Intl.ListFormat("en-GB"); // "breakfast, lunch and dinner"

/** When a place is usually crowded, by the rules in nettworth/peak_times.py. This is never live. */
export function PeakTimes({ peakTimes }: { peakTimes: Found | null }) {
  const { busiest = [], queue_mealtimes = [], updated } = peakTimes ?? {};
  return (
    <section aria-labelledby="peak-times">
      <h2 id="peak-times">Peak times</h2>
      {busiest.length > 0 ? (
        <>
          <h3 id="busiest">Usually busiest</h3>
          <ul className="days" aria-labelledby="busiest">
            {busiest.map((day) => (
              <li key={day}>{day}</li>
            ))}
          </ul>
        </>
      ) : null}
      {/* Both show only if the owner typed in these mealtimes. */}
      {queue_mealtimes.length > 0 ? (
        <p>Reviews mention queues at {AND.format(queue_mealtimes.map((meal) => meal.toLowerCase()))}</p>
      ) : null}
      {busiest.length + queue_mealtimes.length === 0 ? <p>Unknown</p> : null}
      {updated ? (
        <p className="updated">Peak times last updated {LONG_DATE.format(new Date(updated))}</p>
      ) : null}
    </section>
  );
}
