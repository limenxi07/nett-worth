interface Pin {
  id: string;
  x: number; // pixels on the screen
  y: number;
}

/**
 * Put pins less than `apart` pixels from each other into one group, so each can be tapped with a
 * thumb. A pin joins the first group whose first pin is close enough. The open place's pin
 * (`alone`) is never grouped, so it can always be seen.
 */
export function groupPins<P extends Pin>(pins: P[], apart: number, alone?: string): P[][] {
  const open = pins.filter((pin) => pin.id === alone);
  const groups: P[][] = [];
  for (const pin of pins) {
    if (pin.id === alone) continue;
    const near = groups.find(([first]) => Math.hypot(first!.x - pin.x, first!.y - pin.y) < apart);
    if (near) near.push(pin);
    else groups.push([pin]);
  }
  return open.length ? [open, ...groups] : groups;
}
