import {
  LngLatBounds,
  Map as MapLibreMap,
  Marker,
  NavigationControl,
  setWorkerUrl,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import { useEffect, useRef, useState } from "react";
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

export default function PlaceMap({ places, open }: { places: Place[]; open: Place | undefined }) {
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

  useEffect(() => {
    if (!map || map === "failed") return;
    let markers: Marker[] = [];
    const draw = () => {
      markers.forEach((marker) => marker.remove());
      markers = drawPins(map, places, open);
    };
    draw();
    map.on("zoomend", draw); // moving sideways does not change which pins overlap
    return () => {
      map.off("zoomend", draw);
      markers.forEach((marker) => marker.remove());
    };
  }, [map, places, open]);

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

function drawPins(map: MapLibreMap, places: Place[], open: Place | undefined): Marker[] {
  const pins = places.map((place) => {
    const { x, y } = map.project(place);
    return { id: place.id, x, y, place };
  });
  return groupPins(pins, PIN_SIZE, open?.id).map((group) => {
    const members = group.map((pin) => pin.place);
    const [first] = members;
    const element = members.length > 1 ? groupPin(map, members) : placePin(first!, first === open);
    return new Marker({ element }).setLngLat(first!).addTo(map);
  });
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

/** Tapping a group zooms in until its places have pins of their own. */
function groupPin(map: MapLibreMap, places: Place[]): HTMLElement {
  const pin = document.createElement("button");
  pin.className = "pin group";
  pin.textContent = String(places.length);
  pin.ariaLabel = `${places.length} places here. Zoom in`;
  pin.addEventListener("click", () => map.fitBounds(around(places), { padding: PIN_SIZE * 1.5 }));
  return pin;
}

function around(places: Place[]): LngLatBounds {
  const bounds = new LngLatBounds();
  places.forEach((place) => bounds.extend(place));
  return bounds;
}
