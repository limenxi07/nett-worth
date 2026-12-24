import { lazy, Suspense, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { PlaceDetails } from "./PlaceDetails";
import { PlaceList } from "./PlaceList";
import { loadPlaces, type Place, PLACE_LINK } from "./places";
import { DEFAULT_START, loadTravelTable } from "./start";
import { StartingPoint } from "./StartingPoint";
import { journey, type Start, startAtStation, type TravelTable } from "./travel";

// MapLibre is most of the app's size, so the list appears without waiting for it.
const PlaceMap = lazy(() => import("./PlaceMap").catch(() => ({ default: MapFailed })));

function MapFailed() {
  return <p className="message">The map could not be loaded. The list has every place.</p>;
}

interface Data {
  places: Place[];
  table: TravelTable;
}

export function App() {
  const [data, setData] = useState<Data | "loading" | "failed">("loading");
  useEffect(() => {
    Promise.all([loadPlaces(), loadTravelTable()]).then(
      ([places, table]) => setData({ places, table }),
      () => setData("failed"),
    );
  }, []);

  if (data === "loading") return <p className="message">Loading places…</p>;
  if (data === "failed") {
    return (
      <p className="message" role="alert">
        The places could not be loaded. Check your connection, then{" "}
        <button onClick={() => window.location.reload()}>try again</button>
      </p>
    );
  }
  return <Loaded {...data} />;
}

function Loaded({ places, table }: Data) {
  const [start, setStart] = useState<Start>(() =>
    startAtStation(table.stations.find((station) => station.name === DEFAULT_START)!),
  );
  const journeys = useMemo(
    () => new Map(places.map((place) => [place.id, journey(place, start, table)])),
    [places, start, table],
  );
  // The map keeps the first order, because it is drawn again if its places change.
  const nearestFirst = useMemo(
    () => places.toSorted((a, b) => journeys.get(a.id)!.minutes - journeys.get(b.id)!.minutes),
    [places, journeys],
  );
  const hash = useSyncExternalStore(onHashChange, () => window.location.hash);
  const now = useNow();
  // The IDs of the places in the group pin last tapped. The list shows only those.
  const [group, setGroup] = useState<string[]>();
  const listScroll = useRef<HTMLDivElement>(null);

  function showGroup(ids: string[] | undefined) {
    setGroup(ids);
    listScroll.current?.scrollTo(0, 0);
  }

  function changeStart(start: Start) {
    setStart(start);
    listScroll.current?.scrollTo(0, 0);
  }

  const openId = hash.startsWith(PLACE_LINK) ? hash.slice(PLACE_LINK.length) : undefined;
  const open = places.find((place) => place.id === openId);
  return (
    <div className="app">
      <header>
        <div>
          <a href="#/">Nett Worth</a>
          <p>Places to eat in the CBD</p>
        </div>
        <StartingPoint start={start} table={table} onChange={changeStart} />
      </header>
      <div className="map">
        <Suspense fallback={<p className="message">Loading map…</p>}>
          <PlaceMap places={places} open={open} group={group} onGroup={showGroup} />
        </Suspense>
      </div>
      <main>
        {/* Hidden rather than removed, so that going back keeps its scroll position. */}
        <div className="scroll" ref={listScroll} hidden={openId !== undefined}>
          <PlaceList
            places={nearestFirst}
            journeys={journeys}
            group={group}
            onShowAll={() => showGroup(undefined)}
            now={now}
          />
        </div>
        {openId !== undefined ? (
          <div className="scroll" key={openId}>
            <a className="back" href="#/">
              ‹ Back to the list
            </a>
            {open ? (
              <PlaceDetails place={open} journey={journeys.get(open.id)!} start={start} now={now} />
            ) : (
              <p>This place is not in the app.</p>
            )}
          </div>
        ) : null}
      </main>
    </div>
  );
}

function onHashChange(changed: () => void) {
  window.addEventListener("hashchange", changed);
  return () => window.removeEventListener("hashchange", changed);
}

/** The time, kept fresh so that "Open now" does not go stale while the app is left open. */
function useNow(): Date {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 30_000);
    return () => clearInterval(timer);
  }, []);
  return now;
}
