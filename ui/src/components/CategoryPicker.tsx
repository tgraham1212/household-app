// A transaction's category, changed in place (requirement 11.38, design Decisions 2 to 4):
// the category's name and a small arrow; chosen, a compact list of the owner's categories
// by group, with "Every time for {vendor}" under it. Picking saves at once; Escape or a
// click elsewhere closes the list and changes nothing. A list, not a native drop-down: a
// closed drop-down changes its value as the arrow keys move, and each change would save.

import { type KeyboardEvent, useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from "react";

import { Checkbox } from "./Checkbox";
import styles from "./CategoryPicker.module.css";
import type { CategoryGroupChoice } from "./CategorySelect";

export interface CategoryPickerProps {
  /** What a screen reader calls the control, such as "Category of Noodle Garden, 11 Dec 2026". */
  label: string;
  /** The transaction's vendor, for "Every time for {vendor}". */
  vendor: string;
  /** The category now, or null while the transaction is to sort. */
  current: { id: number; name: string } | null;
  /** The owner's groups and categories, in order; undefined until they arrive. */
  groups: readonly CategoryGroupChoice[] | undefined;
  /** How many other transactions an "every time" rule for this category would change. */
  onReach: (categoryId: number) => Promise<number>;
  /** A category picked: for this transaction alone, or every time for its vendor. */
  onPick: (categoryId: number, everyTime: boolean) => void;
}

/** The room the open list needs below the control before it opens upward instead. */
const ROOM_BELOW = 320;

/** How many other transactions an "every time" rule changes, in words (as 11.22). */
export function reachWords(count: number): string {
  if (count === 0) return "No other transactions change";
  return count === 1 ? "1 other transaction changes too" : `${count.toLocaleString("en-US")} other transactions change too`;
}

export function CategoryPicker({ label, vendor, current, groups, onReach, onPick }: CategoryPickerProps) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [everyTime, setEveryTime] = useState(false);
  const [reach, setReach] = useState<number | null>(null);
  const [upward, setUpward] = useState(false);
  const wrapper = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLDivElement>(null);
  // The newest onReach, so that a caller's fresh function on each render asks nothing again.
  const reachFor = useRef(onReach);
  reachFor.current = onReach;

  const options = useMemo(() => (groups ?? []).flatMap((group) => group.categories), [groups]);
  const activeId = options[active]?.id;

  function openList() {
    const at = current ? options.findIndex((option) => option.id === current.id) : -1;
    setActive(Math.max(0, at));
    setEveryTime(false);
    const box = button.current?.getBoundingClientRect();
    setUpward(box !== undefined && window.innerHeight - box.bottom < ROOM_BELOW && box.top > window.innerHeight - box.bottom);
    setOpen(true);
  }

  function close(focusBack: boolean) {
    setOpen(false);
    if (focusBack) button.current?.focus();
  }

  function pick(categoryId: number) {
    const same = current !== null && categoryId === current.id && !everyTime;
    close(true);
    if (!same) onPick(categoryId, everyTime);
  }

  // Opened, the list takes the focus and shows the active category.
  useLayoutEffect(() => {
    if (open) list.current?.focus();
  }, [open]);
  useEffect(() => {
    if (!open || activeId === undefined) return;
    document.getElementById(`${id}-${activeId}`)?.scrollIntoView?.({ block: "nearest" });
  }, [open, activeId, id]);

  // A click outside closes the list, with nothing saved.
  useEffect(() => {
    if (!open) return;
    const outside = (event: MouseEvent) => {
      if (!wrapper.current?.contains(event.target as Node)) close(false);
    };
    document.addEventListener("mousedown", outside);
    return () => document.removeEventListener("mousedown", outside);
  }, [open]);

  // Ticked, the list says how far a rule for the active category reaches. A later answer
  // replaces an earlier one.
  useEffect(() => {
    setReach(null);
    if (!open || !everyTime || activeId === undefined) return;
    let live = true;
    reachFor.current(activeId).then(
      (count) => live && setReach(count),
      () => {},
    );
    return () => {
      live = false;
    };
  }, [open, everyTime, activeId]);

  if (!groups || groups.length === 0) {
    return <span>{current?.name ?? "To sort"}</span>;
  }

  function onButtonKey(event: KeyboardEvent) {
    if (open) return;
    if (event.key === "Enter" || event.key === " " || event.key === "ArrowDown") {
      event.preventDefault();
      openList();
    }
  }

  function onListKey(event: KeyboardEvent) {
    const last = options.length - 1;
    const move = (to: number) => {
      event.preventDefault();
      setActive(Math.min(last, Math.max(0, to)));
    };
    if (event.key === "ArrowDown") move(active + 1);
    else if (event.key === "ArrowUp") move(active - 1);
    else if (event.key === "Home") move(0);
    else if (event.key === "End") move(last);
    else if (event.key === "Enter") {
      event.preventDefault();
      if (activeId !== undefined) pick(activeId);
    } else if (event.key === "Escape") {
      event.preventDefault();
      close(true);
    } else if (event.key.length === 1 && /\S/.test(event.key)) {
      // A letter: the next category starting with it, round from the top.
      const letter = event.key.toLocaleLowerCase();
      for (let step = 1; step <= options.length; step += 1) {
        const at = (active + step) % options.length;
        if (options[at].name.toLocaleLowerCase().startsWith(letter)) {
          move(at);
          break;
        }
      }
    }
  }

  return (
    <span
      ref={wrapper}
      className={styles.picker}
      onBlur={(event) => {
        if (open && !wrapper.current?.contains(event.relatedTarget as Node | null)) close(false);
      }}
    >
      <button
        ref={button}
        type="button"
        className={current ? styles.button : `${styles.button} ${styles.toSort}`}
        aria-label={`${label}: ${current?.name ?? "to sort"}`}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? `${id}-list` : undefined}
        onClick={() => (open ? close(true) : openList())}
        onKeyDown={onButtonKey}
      >
        {current?.name ?? "Choose a category"}
        <span className={styles.arrow} aria-hidden="true">
          ▾
        </span>
      </button>
      {open && (
        <span className={upward ? `${styles.pop} ${styles.up}` : styles.pop}>
          <div
            ref={list}
            id={`${id}-list`}
            role="listbox"
            tabIndex={0}
            aria-label={`Categories for ${vendor}`}
            aria-activedescendant={activeId === undefined ? undefined : `${id}-${activeId}`}
            className={styles.list}
            onKeyDown={onListKey}
          >
            {groups.map((group) => (
              <div key={group.id} role="group" aria-labelledby={`${id}-g${group.id}`}>
                <div id={`${id}-g${group.id}`} className={styles.heading} role="presentation">
                  {group.name}
                </div>
                {group.categories.map((category) => {
                  const isActive = category.id === activeId;
                  return (
                    <div
                      key={category.id}
                      id={`${id}-${category.id}`}
                      role="option"
                      aria-selected={category.id === current?.id}
                      className={isActive ? `${styles.option} ${styles.active}` : styles.option}
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={() => pick(category.id)}
                    >
                      {category.name}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
          <span
            className={styles.every}
            onKeyDown={(event) => {
              if (event.key === "Escape") {
                event.preventDefault();
                close(true);
              }
            }}
          >
            <Checkbox label={`Every time for ${vendor}`} checked={everyTime} onChange={setEveryTime} />
            {everyTime && reach !== null && <span className={styles.reach}>{reachWords(reach)}</span>}
          </span>
        </span>
      )}
    </span>
  );
}
