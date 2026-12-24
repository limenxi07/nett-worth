import type { Place } from "./places";
import type { Journey, Start } from "./travel";

/** The total, such as "12 min", or "12 min (rough estimate)". */
export function Minutes({ journey }: { journey: Journey }) {
  return (
    <>
      <strong>{journey.minutes || "Under 1"} min</strong>
      {journey.rough ? " (rough estimate)" : null}
    </>
  );
}

/** Rows for a place's list of details. */
export function TravelTime({ place, journey, start }: { place: Place; journey: Journey; start: Start }) {
  const nearest = place.nearest_stations?.[0];
  return (
    <>
      <dt>Travel</dt>
      <dd>
        <Minutes journey={journey} /> from {start.name}
        <span className="route">{journey.route}</span>
        {journey.walkOnly ? null : <span className="note">For a weekday at noon</span>}
        <a className="maps" href={directions(start, place)} target="_blank" rel="noopener noreferrer">
          Directions in Google Maps
        </a>
      </dd>
      <dt>Nearest MRT</dt>
      <dd>{nearest ? `${nearest.name}, ${nearest.walking_minutes || "under 1"} min walk` : "Unknown"}</dd>
    </>
  );
}

/** https://developers.google.com/maps/documentation/urls/get-started#directions-action */
function directions(start: Start, place: Place): string {
  const question = new URLSearchParams({
    api: "1",
    origin: `${start.lat},${start.lon}`,
    destination: `${place.name}, ${place.address}`,
    destination_place_id: place.id,
    travelmode: "transit",
  });
  return `https://www.google.com/maps/dir/?${question}`;
}
