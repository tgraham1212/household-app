// A table's column heading that sorts, and may filter (round 10, option C; design Decision 6
// of search-and-filters). The heading is a small button with the column's name, an arrow
// while the list is sorted by it, and, on a heading that filters, a funnel. While its filter
// is on the heading is drawn brighter and underlined. A heading with a menu opens a small
// panel under it; Escape or a click elsewhere closes it, and the arrow keys move between its
// choices. The table cell holding the heading takes `aria-sort={ariaSort(sorted)}`.

import {
  type KeyboardEvent,
  type ReactNode,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
} from "react";

import type { SortOrder } from "../api/client";
import styles from "./ColumnHeading.module.css";

/** The order as a table cell's `aria-sort` says it, or nothing when another column sorts. */
export function ariaSort(sorted: SortOrder | null): "ascending" | "descending" | undefined {
  if (sorted === null) return undefined;
  return sorted === "asc" ? "ascending" : "descending";
}

export interface ColumnHeadingProps {
  /** The column's name, such as "Amount". */
  label: string;
  /** This column's order while the list is sorted by it, or null. */
  sorted: SortOrder | null;
  /** Chosen on a heading with no menu: sort by this column, or turn its order around. */
  onSort?: () => void;
  /** Set while this column's filter is on. */
  filtered?: boolean;
  /** The menu's content, given a way to close the menu. A heading with a menu filters. */
  menu?: (close: () => void) => ReactNode;
}

/** The space kept between an open menu and the window's edge. */
const EDGE = 8;

const FOCUSABLE = 'button:not(:disabled), input:not(:disabled), [role="radio"]';

export function ColumnHeading({ label, sorted, onSort, filtered = false, menu }: ColumnHeadingProps) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [edge, setEdge] = useState<"left" | "right">("left");
  const wrapper = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);

  const spoken = [label, sorted && `sorted ${ariaSort(sorted)}`, filtered && "filtered"].filter(Boolean).join(", ");

  function close() {
    setOpen(false);
    button.current?.focus();
  }

  // Keep the open menu inside the window, and put the keyboard on its chosen choice.
  useLayoutEffect(() => {
    if (!open || !panel.current) return;
    const box = panel.current.getBoundingClientRect();
    setEdge(box.right > window.innerWidth - EDGE ? "right" : "left");
    const choices = Array.from(panel.current.querySelectorAll<HTMLElement>(FOCUSABLE));
    (choices.find((choice) => choice.getAttribute("aria-checked") === "true") ?? choices[0])?.focus();
  }, [open]);

  // A click anywhere else closes the menu and changes nothing.
  useEffect(() => {
    if (!open) return;
    const elsewhere = (event: MouseEvent) => {
      if (!wrapper.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", elsewhere);
    return () => document.removeEventListener("mousedown", elsewhere);
  }, [open]);

  function keyed(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close();
      return;
    }
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    const choices = Array.from(panel.current?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? []);
    if (choices.length === 0) return;
    const at = choices.indexOf(document.activeElement as HTMLElement);
    const step = event.key === "ArrowDown" ? 1 : -1;
    choices[(at + step + choices.length) % choices.length].focus();
  }

  return (
    <span ref={wrapper} className={styles.wrapper}>
      <button
        ref={button}
        type="button"
        className={styles.heading}
        aria-label={spoken}
        aria-haspopup={menu ? "dialog" : undefined}
        aria-expanded={menu ? open : undefined}
        aria-controls={menu && open ? id : undefined}
        data-sorted={sorted ? "" : undefined}
        data-filtered={filtered ? "" : undefined}
        onClick={() => (menu ? setOpen(!open) : onSort?.())}
      >
        {label}
        {menu && (
          <svg data-funnel="" className={styles.funnel} width="9" height="9" viewBox="0 0 10 10" aria-hidden="true">
            <path d="M0.5 1H9.5L6 5.2V9L4 8V5.2Z" fill="currentColor" />
          </svg>
        )}
        {sorted && <span className={styles.arrow}>{sorted === "asc" ? "↑" : "↓"}</span>}
      </button>
      {menu && open && (
        <div
          ref={panel}
          id={id}
          role="dialog"
          aria-label={label}
          className={styles.menu}
          data-edge={edge}
          onKeyDown={keyed}
        >
          {menu(close)}
        </div>
      )}
    </span>
  );
}

/** A titled set of choices in a heading's menu, one of which is chosen. */
export function MenuGroup({ label, children }: { label: string; children: ReactNode }) {
  const id = useId();
  return (
    <div role="radiogroup" aria-labelledby={id} className={styles.group}>
      <p id={id} className={styles.groupLabel}>
        {label}
      </p>
      {children}
    </div>
  );
}

/** One choice of a `MenuGroup`, marked while it is chosen. */
export function MenuChoice({
  checked,
  onChoose,
  children,
}: {
  checked: boolean;
  onChoose: () => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={checked}
      tabIndex={checked ? 0 : -1}
      className={styles.choice}
      onClick={onChoose}
    >
      <span className={styles.dot} aria-hidden="true" />
      {children}
    </button>
  );
}

/** A tick box in a heading's menu, set in under a group's name with `indent`. */
export function MenuCheck({
  label,
  checked,
  onChange,
  indent = false,
  mixed = false,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  indent?: boolean;
  /** Some, not all, of what this box stands for is ticked, such as a group's categories. */
  mixed?: boolean;
}) {
  return (
    <label className={styles.check} data-indent={indent ? "" : undefined}>
      <input
        type="checkbox"
        className={styles.box}
        checked={checked}
        ref={(box) => {
          if (box) box.indeterminate = mixed && !checked;
        }}
        onChange={(event) => onChange(event.target.checked)}
      />
      {label}
    </label>
  );
}
