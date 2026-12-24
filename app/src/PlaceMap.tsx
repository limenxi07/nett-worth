import {
  LngLatBounds,
  Map as MapLibreMap,
  Marker,
  NavigationControl,
  setWorkerUrl,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { useEffect, useEffectEvent, useRef, useState } from "react";
import { groupPins } from "./groupPins";
import { linkTo, type Place } from "./places";

setWorkerUrl(workerUrl);

// OneMap's terms require its logo and this text: https://www.onemap.gov.sg/docs/maps/
const ATTRIBUTION =
  '<img src="https://www.onemap.gov.sg/web-assets/images/logo/om_logo.png" alt="" width="16" height="16"> ' +
  '<a href="https://www.onemap.gov.sg/" target="_blank" rel="noopener noreferrer">OneMap</a> © contributors | ' +
  '<a href="https://www.sla.gov.sg/" target="_blank" rel="noopener noreferrer">Singapore Land Authority</a>';
const TILES = "https://www.onemap.gov.sg/maps/tiles/Default_HD/{z}/{x}/{y}.png";
const SINGAPORE: [number, number, number, number] = [103.502, 1.16, 104.11475, 1.56073];
const PIN_SIZE = 44; // pixels: big enough for a thumb
const PLACE_ZOOM = 16.5;
const CLICK_DELAY = 300; // milliseconds: a phone's click can come this long after the finger lifts

interface Props {
  places: Place[]; // every place, to choose what the map shows at first
  found: Place[]; // the places to give pins, as well as the open one
  open: Place | undefined;
  group: string[] | undefined; // the IDs in the group pin last tapped
  onGroup: (ids: string[] | undefined) => void;
}

export default function PlaceMap({ places, found, open, group, onGroup }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<MapLibreMap | "failed">();

  useEffect(() => {
    let created: MapLibreMap;
    try {
      created = createMap(container.current!, places);
    } catch {
      setMap("failed"); // the browser has no WebGL2
      return;
    }
    setMap(created);
    return () => created.remove();
  }, [places]);

  const tapGroup = useEffectEvent((map: MapLibreMap, ids: string[]) => {
    // The open place has a pin of its own. Closing it can put it back in this group, so look the
    // group up as it will be then.
    const whole = groupPlaces(map, found).find((one) => one.includes(ids[0]!))!;
    onGroup(sameGroup(whole, group) ? undefined : whole);
    if (open) window.location.hash = "#/";
  });

  const markGroup = useEffectEvent((markers: Marker[]) => {
    for (const marker of markers) {
      const element = marker.getElement();
      if (element.dataset.ids) element.ariaPressed = String(sameGroup(element.dataset.ids.split(" "), group));
    }
  });

  // Opening a place zooms the map too, but going back should still show the same group. So only
  // a zoom by the user can end it, once no pin stands for those places.
  const endGroup = useEffectEvent((map: MapLibreMap) => {
    if (group && !groupPlaces(map, found).some((one) => sameGroup(one, group))) onGroup(undefined);
  });

  const pins = useRef<Marker[]>([]);
  useEffect(() => {
    if (!map || map === "failed") return;
    const draw = () => {
      pins.current.forEach((marker) => marker.remove());
      pins.current = drawPins(map, found, open, (ids) => tapGroup(map, ids));
      markGroup(pins.current);
    };
    // Touching a pin stops the map's zoom. Drawing new pins then would remove the one being touched
    // before its click arrives, and the tap would be lost. So wait until the tap is over.
    let pressed = false;
    let waiting = false;
    let timer: number | undefined;
    const press = (event: Event) => {
      if (!(event.target as Element).closest(".pin")) return;
      clearTimeout(timer);
      pressed = true;
    };
    const release = () => {
      if (!pressed) return;
      clearTimeout(timer);
      timer = window.setTimeout(() => {
        pressed = false;
        if (waiting) draw();
        waiting = false;
      }, CLICK_DELAY);
    };
    const onZoomEnd = (event: { originalEvent?: unknown }) => {
      if (event.originalEvent) endGroup(map);
      if (pressed) waiting = true;
      else draw(); // moving sideways does not change which pins overlap, so only zooming needs this
    };
    draw();
    map.on("zoomend", onZoomEnd);
    const listeners = new AbortController();
    const { signal } = listeners;
    for (const type of ["touchstart", "mousedown"]) {
      map.getContainer().addEventListener(type, press, { capture: true, passive: true, signal }); // before the map's own
    }
    for (const type of ["touchend", "touchcancel", "mouseup"]) {
      document.addEventListener(type, release, { signal });
    }
    return () => {
      map.off("zoomend", onZoomEnd);
      listeners.abort();
      clearTimeout(timer);
      pins.current.forEach((marker) => marker.remove());
    };
  }, [map, found, open]);

  useEffect(() => markGroup(pins.current), [group]);

  useEffect(() => {
    if (!map || map === "failed" || !open) return;
    map.easeTo({ center: open, zoom: Math.max(map.getZoom(), PLACE_ZOOM) });
  }, [map, open]);

  return (
    <>
      <div ref={container} className="canvas" />
      {map === "failed" ? (
        <p className="message">This browser cannot show the map. The list has every place.</p>
      ) : null}
    </>
  );
}

function createMap(container: HTMLElement, places: Place[]): MapLibreMap {
  const map = new MapLibreMap({
    container,
    style: {
      version: 8,
      sources: {
        onemap: {
          type: "raster",
          tiles: [TILES],
          tileSize: 128, // these are 256 pixels wide, so they stay sharp on phone screens
          minzoom: 11,
          maxzoom: 19,
          bounds: SINGAPORE,
          attribution: ATTRIBUTION,
        },
      },
      layers: [{ id: "onemap", type: "raster", source: "onemap" }],
    },
    bounds: around(places),
    fitBoundsOptions: { padding: PIN_SIZE },
    maxBounds: SINGAPORE,
    maxZoom: 20, // close enough to separate stalls a few metres apart
    attributionControl: { compact: false }, // compact would hide it behind a button on phones
    dragRotate: false,
    pitchWithRotate: false,
    touchPitch: false,
  });
  map.touchZoomRotate.disableRotation();
  map.keyboard.disableRotation();
  map.addControl(new NavigationControl({ showCompass: false }));
  return map;
}

function drawPins(
  map: MapLibreMap,
  found: Place[],
  open: Place | undefined,
  onTapGroup: (ids: string[]) => void,
): Marker[] {
  const places = open && !found.includes(open) ? [...found, open] : found;
  const byId = new Map(places.map((place) => [place.id, place]));
  return groupPlaces(map, places, open).map((ids) => {
    const first = byId.get(ids[0]!)!;
    const element = ids.length > 1 ? groupPin(ids, onTapGroup) : placePin(first, first === open);
    return new Marker({ element }).setLngLat(first).addTo(map);
  });
}

/** The IDs of the places each pin stands for, at the map's present zoom. */
function groupPlaces(map: MapLibreMap, places: Place[], alone?: Place): string[][] {
  const pins = places.map((place) => {
    const { x, y } = map.project(place);
    return { id: place.id, x, y };
  });
  return groupPins(pins, PIN_SIZE, alone?.id).map((group) => group.map((pin) => pin.id));
}

function sameGroup(one: string[], other: string[] | undefined): boolean {
  return one.join(" ") === other?.join(" ");
}

function placePin(place: Place, selected: boolean): HTMLElement {
  const pin = document.createElement("a");
  pin.className = selected ? "pin current" : "pin";
  pin.href = linkTo(place);
  pin.title = place.name;
  pin.ariaLabel = place.name;
  if (selected) pin.ariaCurrent = "true";
  return pin;
}

/** Tapping a group shows its places in the list. Some share one exact spot, so zooming in could
 * never give each its own pin. */
function groupPin(ids: string[], onTap: (ids: string[]) => void): HTMLElement {
  const pin = document.createElement("button");
  pin.className = "pin group";
  pin.textContent = String(ids.length);
  pin.ariaLabel = `${ids.length} places here. Show them in the list`;
  pin.dataset.ids = ids.join(" ");
  pin.addEventListener("click", () => onTap(ids));
  return pin;
}

function around(places: Place[]): LngLatBounds {
  const bounds = new LngLatBounds();
  places.forEach((place) => bounds.extend(place));
  return bounds;
}
