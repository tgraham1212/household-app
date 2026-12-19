// A search box (round 10, option C; design Decision 6 of search-and-filters): a field with a
// magnifier. The text is told 300 ms after the last key, or at once on Enter; Escape empties
// it. The browser's own clear cross is hidden, because "Clear all" does that job. The browser
// is asked not to remember what is typed (requirement 2.12).

import { type KeyboardEvent, useEffect, useRef, useState } from "react";

import styles from "./SearchBox.module.css";

/** How long the box waits after the last key before telling the text. */
export const SEARCH_PAUSE_MS = 300;
/** The longest search the engine takes. */
export const LONGEST_SEARCH = 100;

export interface SearchBoxProps {
  /** What a screen reader calls the box, such as "Search transactions". */
  label: string;
  /** The faint words shown while the box is empty. */
  placeholder: string;
  /** The search now. A change from outside, such as Clear all, shows in the box. */
  value: string;
  /** Told the text, trimmed, when it changes. */
  onSearch: (text: string) => void;
}

export function SearchBox({ label, placeholder, value, onSearch }: SearchBoxProps) {
  const [text, setText] = useState(value);
  const told = useRef(value.trim());
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  // The newest onSearch, so a caller's fresh function on each render is the one told.
  const tell = useRef(onSearch);
  tell.current = onSearch;

  useEffect(() => {
    told.current = value.trim();
    setText((now) => (now.trim() === value.trim() ? now : value));
  }, [value]);

  useEffect(() => () => {
    if (timer.current !== null) clearTimeout(timer.current);
  }, []);

  function tellNow(next: string) {
    if (timer.current !== null) clearTimeout(timer.current);
    timer.current = null;
    const trimmed = next.trim();
    if (trimmed === told.current) return;
    told.current = trimmed;
    tell.current(trimmed);
  }

  function changed(next: string) {
    setText(next);
    if (timer.current !== null) clearTimeout(timer.current);
    timer.current = setTimeout(() => tellNow(next), SEARCH_PAUSE_MS);
  }

  function keyed(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Enter") {
      event.preventDefault();
      tellNow(text);
    } else if (event.key === "Escape" && text !== "") {
      event.preventDefault();
      setText("");
      tellNow("");
    }
  }

  return (
    <div className={styles.box} role="search">
      <svg className={styles.glass} width="14" height="14" viewBox="0 0 16 16" aria-hidden="true">
        <circle cx="6.5" cy="6.5" r="5" fill="none" stroke="currentColor" strokeWidth="1.6" />
        <path d="M10.3 10.3L14.5 14.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
      <input
        className={styles.field}
        type="search"
        aria-label={label}
        placeholder={placeholder}
        value={text}
        maxLength={LONGEST_SEARCH}
        onChange={(event) => changed(event.target.value)}
        onKeyDown={keyed}
        autoComplete="off"
        autoCorrect="off"
        autoCapitalize="off"
        spellCheck={false}
      />
    </div>
  );
}
