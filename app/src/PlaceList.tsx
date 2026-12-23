import { Categories } from "./Categories";
import { OpenStatus } from "./OpenStatus";
import { linkTo, type Place } from "./places";

export function PlaceList({ places, now }: { places: Place[]; now: Date }) {
  return (
    <>
      <h1 className="count">{places.length} places</h1>
      <ul className="places">
        {places.map((place) => (
          <li key={place.id}>
            <a href={linkTo(place)}>
              <span className="name">{place.name}</span>
              <OpenStatus hours={place.hours} now={now} />
              <span className="kind">{[place.place_type, ...(place.cuisines ?? ["Cuisine unknown"])].join(" · ")}</span>
              <Categories categories={place.categories} />
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}
