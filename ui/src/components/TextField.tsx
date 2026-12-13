// A labelled field for one line of text or a password. A rule the person must
// meet is stated under the field. The browser is asked not to remember what
// is typed (requirement 2.12).

import { useId } from "react";

import styles from "./TextField.module.css";

export interface TextFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  /** A password field hides what is typed. */
  kind?: "text" | "password";
  /** A rule the value must meet, such as "At least 12 characters." */
  hint?: string;
  /** Set when the value was refused. The outline takes the loss colour. */
  wrong?: boolean;
  disabled?: boolean;
  autoFocus?: boolean;
}

export function TextField({
  label,
  value,
  onChange,
  kind = "text",
  hint,
  wrong = false,
  disabled = false,
  autoFocus = false,
}: TextFieldProps) {
  const id = useId();
  const hintId = `${id}-hint`;
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <input
        id={id}
        className={styles.control}
        type={kind}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={wrong || undefined}
        aria-describedby={hint ? hintId : undefined}
        disabled={disabled}
        autoFocus={autoFocus}
        autoComplete="off"
        autoCorrect="off"
        autoCapitalize="off"
        spellCheck={false}
      />
      {hint && (
        <p id={hintId} className={styles.hint}>
          {hint}
        </p>
      )}
    </div>
  );
}
