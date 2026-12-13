// A labelled drop-down list of a few choices, such as the profiles.

import { useId } from "react";

// A drop-down is drawn exactly as a text field is, so it shares that stylesheet.
import styles from "./TextField.module.css";

export interface SelectFieldProps {
  label: string;
  /** The choices, in the order they are listed. */
  options: readonly string[];
  /** The choice that is selected. */
  value: string;
  onChange: (value: string) => void;
  disabled?: boolean;
}

export function SelectField({ label, options, value, onChange, disabled = false }: SelectFieldProps) {
  const id = useId();
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <select
        id={id}
        className={styles.control}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={disabled}
        autoComplete="off"
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </div>
  );
}
