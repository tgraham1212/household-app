// A boxed row of buttons choosing one of a few ways to show something, such
// as Table or Charts, or the Register's filters. The chosen one is filled.

import styles from "./Switch.module.css";

export interface SwitchOption<Id extends string> {
  id: Id;
  label: string;
}

export interface SwitchProps<Id extends string> {
  /** What is being chosen, said to a screen reader. */
  label: string;
  options: readonly SwitchOption<Id>[];
  value: Id;
  onChange: (id: Id) => void;
}

export function Switch<Id extends string>({ label, options, value, onChange }: SwitchProps<Id>) {
  return (
    <span role="group" aria-label={label} className={styles.box}>
      {options.map(({ id, label: text }) => (
        <button key={id} type="button" className={styles.option} aria-pressed={id === value} onClick={() => onChange(id)}>
          {text}
        </button>
      ))}
    </span>
  );
}
