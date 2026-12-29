import { useEffect, useRef } from "react";
import { AirconAnswer } from "./AirconAnswer";
import { Categories } from "./Categories";
import { DateNightTag } from "./DateNightTag";
import { LONG_DATE } from "./dates";
import { formatTimes, today } from "./hours";
import { NettMenu } from "./NettMenu";
import { OpenStatus } from "./OpenStatus";
import { PeakTimes } from "./PeakTimes";
import { DAYS, type Hours, type Place } from "./places";
import { Ratings } from "./Ratings";
import { ReportError } from "./ReportError";
import type { Journey, Start } from "./travel";
import { TravelTime } from "./TravelTime";
import { TypicalSpend } from "./TypicalSpend";
import { VoucherAnswer } from "./VoucherAnswer";

interface Props {
  place: Place;
  journey: Journey;
  start: Start;
  now: Date;
}

export function PlaceDetails({ place, journey, start, now }: Props) {
  // So that a screen reader, or a tap on the map, moves on to the place just opened.
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus(), []);

  return (
    <>
      <article>
        <title>{`${place.name} · Nett Worth`}</title>
        <h1 ref={heading} tabIndex={-1}>
          {place.name}
        </h1>
        <Categories categories={place.categories} />
        <DateNightTag date_night={place.date_night} />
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
          <TravelTime place={place} journey={journey} start={start} />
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
        <AirconAnswer aircon={place.aircon} />
        <VoucherAnswer vouchers={place.cdc_vouchers} />
        <PeakTimes peakTimes={place.peak_times} />
        {/* The last of the details, because it can be very long. */}
        <NettMenu menu={place.menu} googleMaps={place.google_maps} now={now} />
      </article>
      <ReportError place={place} />
    </>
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
