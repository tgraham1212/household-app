// A few choices as words in the views row, one chosen at a time: the chosen one
// is underlined in the accent colour. Each button may say a fuller name to a
// screen reader. The Overview's periods, Performance's periods and the
// investment views' filters are all made of these.

import styles from "./WordChoice.module.css";

export interface WordOption<Id extends string> {
  id: Id;
  /** What the button says. */
  word: string;
  /** A fuller name for a screen reader, such as "3 months" for 3M. */
  name?: string;
}

export interface WordChoiceProps<Id extends string> {
  /** What is being chosen, said to a screen reader. */
  label: string;
  options: readonly WordOption<Id>[];
  value: Id;
  onChange: (id: Id) => void;
}

export function WordChoice<Id extends string>({ label, options, value, onChange }: WordChoiceProps<Id>) {
  return (
    <span role="group" aria-label={label} className={styles.group}>
      {options.map(({ id, word, name }) => (
        <button
          key={id}
          type="button"
          className={styles.word}
          aria-pressed={id === value}
          aria-label={name}
          onClick={() => onChange(id)}
        >
          {word}
        </button>
      ))}
    </span>
  );
}
