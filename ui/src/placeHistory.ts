// The places the owner has been to, so the mouse's back and forward buttons can
// move between them as in a browser. Only the section and the view are kept, not
// an opened row or a page of the register. The list lives in memory in the
// component that uses it, so it goes when the profile is locked (requirement 8.13).

import { useCallback, useEffect, useState } from "react";

export interface Place {
  section: string;
  view: string;
}

interface Trail {
  places: Place[];
  at: number;
}

const BACK_BUTTON = 3;
const FORWARD_BUTTON = 4;

function same(a: Place, b: Place): boolean {
  return a.section === b.section && a.view === b.view;
}

/** Going somewhere new: what lay ahead is dropped. Going where we already are changes nothing. */
export function visit(trail: Trail, place: Place): Trail {
  if (same(trail.places[trail.at], place)) return trail;
  return { places: [...trail.places.slice(0, trail.at + 1), place], at: trail.at + 1 };
}

/** One step back, or no move at the start. */
export function stepBack(trail: Trail): Trail {
  return trail.at > 0 ? { ...trail, at: trail.at - 1 } : trail;
}

/** One step forward, or no move at the end. */
export function stepForward(trail: Trail): Trail {
  return trail.at < trail.places.length - 1 ? { ...trail, at: trail.at + 1 } : trail;
}

/**
 * The shown place, `go` to move to a new one, and the mouse's back (button 3)
 * and forward (button 4) buttons wired to the list.
 */
export function usePlaceHistory(first: Place): { place: Place; go: (place: Place) => void } {
  const [trail, setTrail] = useState<Trail>({ places: [first], at: 0 });

  const go = useCallback((place: Place) => setTrail((now) => visit(now, place)), []);

  useEffect(() => {
    const onMouse = (event: MouseEvent) => {
      if (event.button !== BACK_BUTTON && event.button !== FORWARD_BUTTON) return;
      // The window's own page navigation is not wanted.
      event.preventDefault();
      // Both mouseup and auxclick arrive for one press; only mouseup moves.
      if (event.type !== "mouseup") return;
      setTrail((now) => (event.button === BACK_BUTTON ? stepBack(now) : stepForward(now)));
    };
    window.addEventListener("mouseup", onMouse);
    window.addEventListener("auxclick", onMouse);
    return () => {
      window.removeEventListener("mouseup", onMouse);
      window.removeEventListener("auxclick", onMouse);
    };
  }, []);

  return { place: trail.places[trail.at], go };
}
