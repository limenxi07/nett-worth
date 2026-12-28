import { Categories } from "./Categories";
import { DateNightTag } from "./DateNightTag";
import { countOf, Unknown } from "./Filters";
import { type Found, type Sort, SORTS } from "./find";
import { OpenStatus } from "./OpenStatus";
import { linkTo, type Place } from "./places";
import type { Journey } from "./travel";
import { Minutes } from "./TravelTime";

interface Props {
  found: Found;
  journeys: Map<string, Journey>; // by place ID
  sort: Sort;
  showVouchers: boolean; // so that each place says why the voucher filter found it
  onSort: (sort: Sort) => void;
  onClear: () => void; // the search and every filter
  group: string[] | undefined; // the IDs to show, if a group pin was tapped
  onShowAll: () => void;
  now: Date;
}

export function PlaceList({ found, journeys, sort, showVouchers, onSort, onClear, group, onShowAll, now }: Props) {
  const shown = group ? found.places.filter((place) => group.includes(place.id)) : found.places;
  return (
    <>
      <div className="count">
        <h1 aria-live="polite">
          {countOf(shown.length)}
          {group ? " here" : ""}
        </h1>
        {group ? <button onClick={onShowAll}>Show all places</button> : null}
        <label>
          Sort by{" "}
          <select value={sort} onChange={(event) => onSort(event.target.value as Sort)}>
            {SORTS.map((sort) => (
              <option key={sort} value={sort}>
                {sort[0]!.toUpperCase() + sort.slice(1)}
              </option>
            ))}
          </select>
        </label>
      </div>
      {group ? null : <Unknown count={found.unknown} />}
      {found.places.length === 0 ? (
        <button className="clear" onClick={onClear}>
          Clear search and filters
        </button>
      ) : null}
      <ul className="places">
        {shown.map((place) => (
          <li key={place.id}>
            <a href={linkTo(place)}>
              <span className="name">{place.name}</span>
              <OpenStatus hours={place.hours} now={now} />
              <span className="kind">
                {[
                  // Tells apart stalls that share a pin.
                  ...(group && place.unit_number ? [place.unit_number] : []),
                  place.place_type,
                  ...(place.cuisines ?? []),
                ].join(" · ")}
              </span>
              <span className="facts">
                Reviews+ {ratingOf(place)} · Spend {spendOf(place)}
              </span>
              {showVouchers && place.cdc_vouchers ? (
                <span className="facts">CDC vouchers: {place.cdc_vouchers.answer}</span>
              ) : null}
              <span className="travel">
                <Minutes journey={journeys.get(place.id)!} /> · {journeys.get(place.id)!.route}
              </span>
              <Categories categories={place.categories} />
              <DateNightTag date_night={place.date_night} />
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}

function ratingOf({ reviews_plus }: Place) {
  if (!reviews_plus) return "unknown";
  if (reviews_plus.rating === null) return "not enough data";
  return <strong>{reviews_plus.rating.toFixed(1)}</strong>;
}

function spendOf({ spend }: Place) {
  if (!spend?.band) return "unknown";
  return (
    <strong>
      {spend.band}
      {spend.estimated ? " est." : ""}
    </strong>
  );
}
