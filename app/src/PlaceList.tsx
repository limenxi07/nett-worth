import { Categories } from "./Categories";
import { OpenStatus } from "./OpenStatus";
import { linkTo, type Place } from "./places";
import type { Journey } from "./travel";
import { Minutes } from "./TravelTime";

interface Props {
  places: Place[];
  journeys: Map<string, Journey>; // by place ID
  group: string[] | undefined; // the IDs to show, if a group pin was tapped
  onShowAll: () => void;
  now: Date;
}

export function PlaceList({ places, journeys, group, onShowAll, now }: Props) {
  const shown = group ? places.filter((place) => group.includes(place.id)) : places;
  return (
    <>
      <div className="count">
        <h1 aria-live="polite">
          {shown.length} places{group ? " here" : ""}
        </h1>
        {group ? <button onClick={onShowAll}>Show all places</button> : null}
      </div>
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
              <span className="travel">
                <Minutes journey={journeys.get(place.id)!} /> · {journeys.get(place.id)!.route}
              </span>
              <Categories categories={place.categories} />
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}
