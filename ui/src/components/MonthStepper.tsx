// Previous and next buttons around a month's name. It holds no data: it
// reports which button was pressed and shows the label it is given.

import styles from "./MonthStepper.module.css";

export interface MonthStepperProps {
  /** The month being shown, for example "November 2026". */
  label: string;
  onPrevious: () => void;
  onNext: () => void;
  /** Set when there is no earlier month to show. */
  previousDisabled?: boolean;
  /** Set when there is no later month to show. */
  nextDisabled?: boolean;
}

function Chevron({ direction }: { direction: "left" | "right" }) {
  return (
    <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
      <path
        d={direction === "left" ? "M7.5 3l-3 3 3 3" : "M4.5 3l3 3-3 3"}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function MonthStepper({
  label,
  onPrevious,
  onNext,
  previousDisabled = false,
  nextDisabled = false,
}: MonthStepperProps) {
  return (
    <div className={styles.stepper}>
      <button
        type="button"
        className={styles.button}
        aria-label="Previous month"
        disabled={previousDisabled}
        onClick={onPrevious}
      >
        <Chevron direction="left" />
      </button>
      <span className={styles.label} aria-live="polite">
        {label}
      </span>
      <button
        type="button"
        className={styles.button}
        aria-label="Next month"
        disabled={nextDisabled}
        onClick={onNext}
      >
        <Chevron direction="right" />
      </button>
    </div>
  );
}
