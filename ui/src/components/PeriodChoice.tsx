// The Overview's periods as words (requirement 11.23), in the style of the
// views: the chosen one is underlined in the accent colour. Each button says
// its full name to a screen reader. Performance offers its own periods
// (requirement 12.33) through `periods`.

import { WordChoice } from "./WordChoice";

export type Period = "MTD" | "3M" | "6M" | "YTD" | "1Y";

export const PERIODS: readonly { id: Period; name: string }[] = [
  { id: "MTD", name: "Month to date" },
  { id: "3M", name: "3 months" },
  { id: "6M", name: "6 months" },
  { id: "YTD", name: "Year to date" },
  { id: "1Y", name: "12 months" },
];

export interface PeriodChoiceProps<Id extends string = Period> {
  value: Id;
  onChange: (period: Id) => void;
  /** The periods offered; the Overview's when left out. */
  periods?: readonly { id: Id; name: string }[];
}

export function PeriodChoice<Id extends string = Period>({ value, onChange, periods }: PeriodChoiceProps<Id>) {
  const offered = periods ?? (PERIODS as unknown as readonly { id: Id; name: string }[]);
  return (
    <WordChoice
      label="Period"
      options={offered.map(({ id, name }) => ({ id, word: id, name }))}
      value={value}
      onChange={onChange}
    />
  );
}
