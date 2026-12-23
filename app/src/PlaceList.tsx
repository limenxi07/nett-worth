import { Categories } from "./Categories";
import { OpenStatus } from "./OpenStatus";
import { linkTo, type Place } from "./places";

interface Props {
  places: Place[];
  group: string[] | undefined; // the IDs to show, if a group pin was tapped
  onShowAll: () => void;
  now: Date;
}

export function PlaceList({ places, group, onShowAll, now }: Props) {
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
                  ...(place.cuisines ?? ["Cuisine unknown"]),
                ].join(" · ")}
              </span>
              <Categories categories={place.categories} />
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}
