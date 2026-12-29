import { useEffect, useRef } from "react";
import { categoryLabel } from "./Categories";
import { EVERYTHING, type Found, type Query } from "./find";
import type { Place } from "./places";

interface Props {
  query: Query;
  cuisines: string[]; // the ones to choose from
  found: Found;
  onChange: (query: Query) => void;
}

const PLACE_TYPES: Place["place_type"][] = ["Hawker", "Restaurant", "Cafe", "Bar"];
const AIRCON: Query["aircon"] = ["Yes", "No"];
const SPENDS = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100];
const MINUTES = [5, 10, 15, 20, 30, 45, 60];
const RATINGS = [3, 3.5, 4, 4.5];

/** The search box, and the button that opens the filters. Every change applies at once. */
export function Filters({ query, cuisines, found, onChange }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const change = (changes: Partial<Query>) => onChange({ ...query, ...changes });
  const { search, sort, ...filters } = query;
  const on = Object.values(filters).filter((value) => (Array.isArray(value) ? value.length : value)).length;
  // Going back to a place hides the list and this box with it. If still open, it would block the page.
  useEffect(() => {
    const close = () => dialog.current?.close();
    window.addEventListener("hashchange", close);
    return () => window.removeEventListener("hashchange", close);
  }, []);
  return (
    <div className="find">
      <input
        type="search"
        aria-label="Search for a place or dish"
        placeholder="Place or dish"
        autoComplete="off"
        maxLength={100}
        value={search}
        onChange={(event) => change({ search: event.target.value })}
      />
      <button onClick={() => dialog.current?.showModal()}>Filters{on ? ` (${on})` : ""}</button>
      <dialog ref={dialog} aria-labelledby="filters-heading">
        <h2 id="filters-heading">Filters</h2>
        <div className="choices">
          <Choice label="Open now" checked={query.openNow} onChange={(openNow) => change({ openNow })} />
          <Choice
            label="CDC vouchers"
            checked={query.cdcVouchers}
            onChange={(cdcVouchers) => change({ cdcVouchers })}
          />
          <Choice label="Date night" checked={query.dateNight} onChange={(dateNight) => change({ dateNight })} />
        </div>
        <Choices
          title="Place type"
          options={PLACE_TYPES}
          chosen={query.placeTypes}
          onChange={(placeTypes) => change({ placeTypes })}
        />
        <Limit
          label="Highest typical spend"
          options={SPENDS}
          text={(dollars) => `Under $${dollars}`}
          value={query.spendUnder}
          onChange={(spendUnder) => change({ spendUnder })}
        />
        <Limit
          label="Longest travel time"
          options={MINUTES}
          text={(minutes) => `${minutes} min`}
          value={query.maxMinutes}
          onChange={(maxMinutes) => change({ maxMinutes })}
        />
        <Limit
          label="Lowest Reviews+"
          options={RATINGS}
          text={(rating) => `${rating.toFixed(1)} or more`}
          value={query.minRating}
          onChange={(minRating) => change({ minRating })}
        />
        <Choices
          title="Aircon"
          options={AIRCON}
          chosen={query.aircon}
          onChange={(aircon) => change({ aircon })}
        />
        <Choices
          title="Cuisine"
          options={cuisines}
          chosen={query.cuisines}
          onChange={(cuisines) => change({ cuisines })}
        />
        <div className="done">
          <div role="status">
            <strong>{countOf(found.places.length)}</strong>
            <Unknown count={found.unknown} />
          </div>
          <button onClick={() => onChange({ ...EVERYTHING, search, sort })}>
            Clear filters
          </button>
          <button onClick={() => dialog.current?.close()}>Done</button>
        </div>
      </dialog>
    </div>
  );
}

export function countOf(places: number): string {
  return `${places} ${places === 1 ? "place" : "places"}`;
}

/** Says how many places are left out only because something about them is unknown. */
export function Unknown({ count }: { count: number }) {
  if (count === 0) return null;
  return (
    <p className="note">
      {count} more {count === 1 ? "is" : "are"} hidden, because something you filter by is unknown
    </p>
  );
}

interface ChoicesProps<T extends string> {
  title: string;
  options: T[];
  chosen: T[];
  onChange: (chosen: T[]) => void;
}

function Choices<T extends string>({ title, options, chosen, onChange }: ChoicesProps<T>) {
  return (
    <fieldset>
      <legend>{title}</legend>
      <div className="choices">
        {options.map((option) => (
          <Choice
            key={option}
            label={categoryLabel(option)}
            checked={chosen.includes(option)}
            onChange={(checked) =>
              onChange(checked ? [...chosen, option] : chosen.filter((one) => one !== option))
            }
          />
        ))}
      </div>
    </fieldset>
  );
}

interface ChoiceProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

function Choice({ label, checked, onChange }: ChoiceProps) {
  return (
    <label>
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      {label}
    </label>
  );
}

interface LimitProps {
  label: string;
  options: number[];
  text: (option: number) => string;
  value: number | null;
  onChange: (value: number | null) => void;
}

function Limit({ label, options, text, value, onChange }: LimitProps) {
  return (
    <label className="limit">
      {label}
      <select
        value={value ?? ""}
        onChange={(event) => onChange(event.target.value ? Number(event.target.value) : null)}
      >
        <option value="">Any</option>
        {options.map((option) => (
          <option key={option} value={option}>
            {text(option)}
          </option>
        ))}
      </select>
    </label>
  );
}
