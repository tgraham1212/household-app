// The size of a box on the screen, for a chart that should fill it. Charts take
// a fixed width and height (docs/style-guide.md); a screen measures the box and
// passes the size in. Where nothing can be measured, as in the tests, the
// fallback is used.

import { useEffect, useRef, useState } from "react";

export interface Size {
  width: number;
  height: number;
}

export function useSize<T extends HTMLElement>(fallback: Size) {
  const ref = useRef<T | null>(null);
  const [size, setSize] = useState<Size>(fallback);
  useEffect(() => {
    const box = ref.current;
    if (!box || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      if (width > 0) {
        setSize((was) =>
          Math.round(width) === was.width && Math.round(height || was.height) === was.height
            ? was
            : { width: Math.round(width), height: Math.round(height || was.height) },
        );
      }
    });
    observer.observe(box);
    return () => observer.disconnect();
  }, []);
  return [ref, size] as const;
}
