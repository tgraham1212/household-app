// A loan's payments for each year until it is paid off, each split into
// principal and interest (13.22, 13.29). Answers "how much of each year's
// payments pays the loan down?". The stacked columns, with the loan's own colours.

import { loanPartColors } from "../tokens/tokens";
import { StackedColumns } from "./StackedColumns";

export interface LoanYear {
  year: number;
  /** Minor units. */
  principal: number;
  interest: number;
}

export interface LoanYearsProps {
  title: string;
  years: readonly LoanYear[];
  formatTick: (value: number) => string;
  formatValue: (value: number) => string;
  width?: number;
  height?: number;
}

export function LoanYears({ title, years, formatTick, formatValue, width = 1180, height = 220 }: LoanYearsProps) {
  return (
    <StackedColumns
      title={title}
      labels={years.map(({ year }) => String(year))}
      series={[
        { name: "Principal", color: loanPartColors.principal, values: years.map(({ principal }) => principal) },
        { name: "Interest", color: loanPartColors.interest, values: years.map(({ interest }) => interest) },
      ]}
      formatTick={formatTick}
      formatValue={formatValue}
      width={width}
      height={height}
    />
  );
}
