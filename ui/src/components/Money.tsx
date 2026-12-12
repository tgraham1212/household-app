// An amount of money, written from its whole minor units (requirements 4.4,
// 4.5 and 7.8).

import { formatMoney, formatWholeUnits } from "../format/money";

export interface MoneyProps {
  /** The amount as a whole number of minor units (cents for US dollars). */
  minor: number;
  /** The 3-letter currency code, such as USD. */
  currency: string;
  /**
   * Show whole currency units, for dense tables. The exact amount stays on
   * the figure as its tooltip.
   */
  whole?: boolean;
}

export function Money({ minor, currency, whole = false }: MoneyProps) {
  const exact = formatMoney(minor, currency);
  return (
    <span className="figures" title={whole ? exact : undefined}>
      {whole ? formatWholeUnits(minor, currency) : exact}
    </span>
  );
}
