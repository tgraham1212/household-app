// One drop-down of the owner's categories (requirement 11.9): each group a
// heading with its categories beneath. Where a whole group may be chosen, as in
// By category, each group also offers "All of" itself.

import { useId } from "react";

import styles from "./TextField.module.css";

export interface CategoryGroupChoice {
  id: number;
  name: string;
  categories: readonly { id: number; name: string }[];
}

/** A category, a whole group, or nothing chosen ("To sort"). */
export type CategoryChoice = { kind: "category"; id: number } | { kind: "group"; id: number } | null;

export interface CategorySelectProps {
  label: string;
  groups: readonly CategoryGroupChoice[];
  value: CategoryChoice;
  onChange: (choice: CategoryChoice) => void;
  /** Offer each whole group as a choice too. */
  wholeGroups?: boolean;
  /** The words for choosing nothing, such as "To sort". With none, nothing cannot be chosen:
   * while nothing is chosen the menu says "Choose", and that line cannot be picked. */
  noneLabel?: string;
  /** Hide the label from sight; a screen reader still says it. */
  hideLabel?: boolean;
  /** The shorter control, for a table row or a side panel. */
  compact?: boolean;
  disabled?: boolean;
}

function encode(choice: CategoryChoice): string {
  return choice === null ? "" : `${choice.kind}:${choice.id}`;
}

function decode(text: string): CategoryChoice {
  if (text === "") return null;
  const [kind, id] = text.split(":");
  return { kind: kind === "group" ? "group" : "category", id: Number(id) };
}

export function CategorySelect({
  label,
  groups,
  value,
  onChange,
  wholeGroups = false,
  noneLabel,
  hideLabel = false,
  compact = false,
  disabled = false,
}: CategorySelectProps) {
  const id = useId();
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={hideLabel ? "visually-hidden" : styles.label}>
        {label}
      </label>
      <select
        id={id}
        className={compact ? `${styles.control} ${styles.compact}` : styles.control}
        value={encode(value)}
        onChange={(event) => onChange(decode(event.target.value))}
        disabled={disabled}
        autoComplete="off"
      >
        {noneLabel !== undefined ? (
          <option value="">{noneLabel}</option>
        ) : (
          value === null && (
            <option value="" disabled>
              Choose
            </option>
          )
        )}
        {groups.map((group) => (
          <optgroup key={group.id} label={group.name}>
            {wholeGroups && <option value={`group:${group.id}`}>All of {group.name}</option>}
            {group.categories.map((category) => (
              <option key={category.id} value={`category:${category.id}`}>
                {category.name}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
    </div>
  );
}
