import { type FormEvent, useRef, useState } from "react";
import { searchPlaces, startFrom } from "./start";
import { findStations, type Point, type Start, startAtStation, type TravelTable } from "./travel";

interface Props {
  start: Start;
  table: TravelTable;
  onChange: (start: Start) => void;
}

const HERE = "your location";

/** The button that says where journeys start, and the box for changing it. */
export function StartingPoint({ start, table, onChange }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [typed, setTyped] = useState("");
  const [found, setFound] = useState<(Point & { name: string })[]>([]);
  const [message, setMessage] = useState("");
  // Closing the box, or asking for something else, gives up on the last question.
  const asking = useRef(new AbortController());
  const stations = findStations(typed, table.stations);

  function askAgain(message: string): AbortSignal {
    asking.current.abort();
    asking.current = new AbortController();
    setFound([]);
    setMessage(message);
    return asking.current.signal;
  }

  function choose(start: Start) {
    onChange(start);
    dialog.current?.close();
  }

  async function chooseAddress(name: string, point: Point, signal = askAgain("")) {
    setMessage("Working out travel times…");
    const start = await startFrom(name, point, table, signal);
    if (!signal.aborted) choose(start);
  }

  async function search(event: FormEvent) {
    event.preventDefault();
    const words = typed.trim();
    if (!words) return;
    const same = stations.find((station) => station.name.toLowerCase() === words.toLowerCase());
    if (same) return choose(startAtStation(same));
    const signal = askAgain("Searching…");
    try {
      const places = await searchPlaces(words, signal);
      if (signal.aborted) return;
      if (places.length === 1) return await chooseAddress(places[0]!.name, places[0]!, signal);
      setFound(places);
      setMessage(places.length ? "Choose one:" : "No address found. Try a postal code or a station.");
    } catch {
      if (signal.aborted) return;
      setMessage("Address search is not working now. Choose a station, or use your location.");
    }
  }

  function useLocation() {
    const signal = askAgain("Finding your location…");
    const failed = () => {
      if (!signal.aborted) {
        setMessage("Your location is not available. Allow it in your browser, or type where you are.");
      }
    };
    if (!navigator.geolocation) return failed();
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        if (signal.aborted) return;
        void chooseAddress(HERE, { lat: coords.latitude, lon: coords.longitude }, signal);
      },
      failed,
      { timeout: 10_000, maximumAge: 60_000 },
    );
  }

  return (
    <>
      <button className="from" onClick={() => dialog.current?.showModal()}>
        <span>From {start.name}</span> <span className="change">Change</span>
      </button>
      <dialog
        ref={dialog}
        aria-labelledby="start-heading"
        onClose={() => {
          askAgain("");
          setTyped("");
        }}
      >
        <h2 id="start-heading">Where are you starting from?</h2>
        <form onSubmit={search}>
          <label htmlFor="start">Station, address or postal code</label>
          <input
            id="start"
            type="search"
            autoComplete="off"
            maxLength={100}
            value={typed}
            onChange={(event) => {
              askAgain("");
              setTyped(event.target.value);
            }}
          />
          <button>Search</button>
        </form>
        <button onClick={useLocation}>Use my location</button>
        <p role="status">{message}</p>
        <ul>
          {(found.length ? [] : stations).map((station) => (
            <li key={station.name}>
              <button onClick={() => choose(startAtStation(station))}>{station.name} station</button>
            </li>
          ))}
          {found.map((place) => (
            <li key={place.name}>
              <button onClick={() => chooseAddress(place.name, place)}>{place.name}</button>
            </li>
          ))}
        </ul>
        <button onClick={() => dialog.current?.close()}>Cancel</button>
      </dialog>
    </>
  );
}
