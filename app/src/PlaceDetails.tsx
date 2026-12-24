import { useEffect, useRef } from "react";
import { Categories } from "./Categories";
import { LONG_DATE } from "./dates";
import { formatTimes, today } from "./hours";
import { NettMenu } from "./NettMenu";
import { OpenStatus } from "./OpenStatus";
import { DAYS, type Hours, type Place } from "./places";
import { Ratings } from "./Ratings";
import { ReportError } from "./ReportError";
import { TypicalSpend } from "./TypicalSpend";

export function PlaceDetails({ place, now }: { place: Place; now: Date }) {
  // So that a screen reader, or a tap on the map, moves on to the place just opened.
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus(), []);

  return (
    <article>
      <title>{`${place.name} · Nett Worth`}</title>
      <h1 ref={heading} tabIndex={-1}>
        {place.name}
      </h1>
      <Categories categories={place.categories} />
      <dl>
        <dt>Type</dt>
        <dd>{place.place_type}</dd>
        {place.cuisines ? (
          <>
            <dt>Cuisine</dt>
            <dd>{place.cuisines.join(", ")}</dd>
          </>
        ) : null}
        <dt>Address</dt>
        <dd>
          {place.address}
          <a className="maps" href={place.google_maps} target="_blank" rel="noopener noreferrer">
            Open in Google Maps
          </a>
        </dd>
      </dl>
      <TypicalSpend spend={place.spend} />
      <Ratings reviewsPlus={place.reviews_plus} />
      <h2>
        Opening hours {place.hours ? <OpenStatus hours={place.hours} now={now} /> : null}
      </h2>
      {place.hours ? <WeekHours hours={place.hours} now={now} /> : <p>Unknown</p>}
      <p className="updated">
        Details and hours last updated {LONG_DATE.format(new Date(place.basics_updated))}
      </p>
      {/* The menu is last because it can be very long, so the link goes before it. */}
      <ReportError place={place} />
      <NettMenu menu={place.menu} googleMaps={place.google_maps} now={now} />
    </article>
  );
}

function WeekHours({ hours, now }: { hours: Hours; now: Date }) {
  return (
    <table>
      <tbody>
        {DAYS.map((day) => (
          <tr key={day} aria-current={day === today(now) ? "date" : undefined}>
            <th scope="row">{day}</th>
            <td>
              {hours[day].length === 0
                ? "Closed"
                : hours[day].map((times) => <div key={times[0]}>{formatTimes(times)}</div>)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
