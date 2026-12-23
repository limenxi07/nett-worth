import { lazy, Suspense, useEffect, useState, useSyncExternalStore } from "react";
import { PlaceDetails } from "./PlaceDetails";
import { PlaceList } from "./PlaceList";
import { loadPlaces, type Place, PLACE_LINK } from "./places";

// MapLibre is most of the app's size, so the list appears without waiting for it.
const PlaceMap = lazy(() => import("./PlaceMap").catch(() => ({ default: MapFailed })));

function MapFailed() {
  return <p className="message">The map could not be loaded. The list has every place.</p>;
}

export function App() {
  const [places, setPlaces] = useState<Place[] | "loading" | "failed">("loading");
  useEffect(() => {
    loadPlaces().then(setPlaces, () => setPlaces("failed"));
  }, []);
  const hash = useSyncExternalStore(onHashChange, () => window.location.hash);
  const now = useNow();

  if (places === "loading") return <p className="message">Loading places…</p>;
  if (places === "failed") {
    return (
      <p className="message" role="alert">
        The places could not be loaded. Check your connection, then{" "}
        <button onClick={() => window.location.reload()}>try again</button>
      </p>
    );
  }

  const openId = hash.startsWith(PLACE_LINK) ? hash.slice(PLACE_LINK.length) : undefined;
  const open = places.find((place) => place.id === openId);
  return (
    <div className="app">
      <header>
        <a href="#/">Nett Worth</a>
        <span>Places to eat in the CBD</span>
      </header>
      <div className="map">
        <Suspense fallback={<p className="message">Loading map…</p>}>
          <PlaceMap places={places} open={open} />
        </Suspense>
      </div>
      <main>
        {/* Hidden rather than removed, so that going back keeps its scroll position. */}
        <div className="scroll" hidden={openId !== undefined}>
          <PlaceList places={places} now={now} />
        </div>
        {openId !== undefined ? (
          <div className="scroll" key={openId}>
            <a className="back" href="#/">
              ‹ All places
            </a>
            {open ? <PlaceDetails place={open} now={now} /> : <p>This place is not in the app.</p>}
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
