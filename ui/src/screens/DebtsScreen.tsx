// Assets, Debts (requirements 13.29 and 13.30; mock-up round 4 B). Each loan,
// the one linked to the primary residence first: what is owed, its rate, its
// payment as principal and interest plus escrow, its next due date, the month
// it is paid off, and its principal and interest for each year until then.
// Below them, the cards and what they owe together. A figure not given reads "–".

import type { Debts, Loan } from "../api/client";
import { LoanYears } from "../charts/LoanYears";
import { ChartBox } from "../charts/ChartBox";
import tableStyles from "../components/DataTable.module.css";
import { Panel } from "../components/Panel";
import { formatShortDay } from "../format/dates";
import { formatMoney } from "../format/money";
import styles from "./investments.module.css";
import { dollars, thousands } from "./investmentParts";

export interface DebtsScreenProps {
  debts: Debts;
}

const NONE = "–";
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** A month as YYYY-MM, written "Nov 2042". */
function monthText(month: string | null): string {
  return month ? `${MONTHS[Number(month.slice(5, 7)) - 1]} ${month.slice(0, 4)}` : NONE;
}

const rateText = (rate: string | null) => (rate === null ? NONE : `${rate}%`);

function paymentText(loan: Loan): string {
  if (!loan.principal_and_interest) return NONE;
  const split = formatMoney(loan.principal_and_interest.minor, loan.principal_and_interest.currency);
  return loan.escrow ? `${split} + ${formatMoney(loan.escrow.minor, loan.escrow.currency)} escrow` : split;
}

function LoanSection({ loan }: { loan: Loan }) {
  return (
    <Panel title={loan.name} note={loan.property ? `linked to ${loan.property}` : undefined}>
      <dl className={styles.estimate}>
        <div>
          <dt>Owed</dt>
          <dd className={`${styles.big} figures`}>{loan.owed ? dollars(loan.owed.minor) : NONE}</dd>
        </div>
        <div>
          <dt>Rate</dt>
          <dd>{rateText(loan.rate)}</dd>
        </div>
        <div>
          <dt>Payment</dt>
          <dd className="figures">{paymentText(loan)}</dd>
        </div>
        <div>
          <dt>Next due</dt>
          <dd>{loan.next_due_on ? formatShortDay(loan.next_due_on) : NONE}</dd>
        </div>
        <div>
          <dt>Paid off</dt>
          <dd>{monthText(loan.paid_off)}</dd>
        </div>
      </dl>
      {loan.years.length > 0 ? (
        <ChartBox height={220} fallbackWidth={1180} grow="window">
          {(size) => (
            <LoanYears
              title={`${loan.name}, each year`}
              years={loan.years.map(({ year, principal, interest }) => ({
                year,
                principal: principal.minor,
                interest: interest.minor,
              }))}
              formatTick={thousands}
              formatValue={(minor) => dollars(minor)}
              {...size}
            />
          )}
        </ChartBox>
      ) : (
        <p className={styles.notes}>Principal and interest by year: {NONE}</p>
      )}
    </Panel>
  );
}

const amount = (value: { minor: number } | null) => (value ? dollars(value.minor) : NONE);

function Cards({ debts }: { debts: Debts }) {
  const headings = ["Card", "Owed", "Statement", "Minimum", "Due", "Rate"];
  return (
    <Panel title="Credit cards">
      <div className={styles.scroll}>
        <table className={tableStyles.table}>
          <caption className={tableStyles.caption}>Each credit card</caption>
          <thead>
            <tr>
              {headings.map((heading) => (
                <th
                  key={heading}
                  scope="col"
                  className={tableStyles.heading}
                  data-align={heading === "Card" || heading === "Due" ? "left" : "right"}
                >
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {debts.cards.map((card) => (
              <tr key={card.id}>
                <th scope="row" className={tableStyles.cell} data-align="left">
                  {card.name}
                </th>
                <td className={tableStyles.cell} data-align="right">
                  {amount(card.owed)}
                </td>
                <td className={tableStyles.cell} data-align="right">
                  {amount(card.statement)}
                </td>
                <td className={tableStyles.cell} data-align="right">
                  {amount(card.minimum)}
                </td>
                <td className={tableStyles.cell} data-align="left">
                  {card.due_on ? formatShortDay(card.due_on) : NONE}
                </td>
                <td className={tableStyles.cell} data-align="right">
                  {rateText(card.rate)}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr data-total="true">
              <th scope="row" className={tableStyles.cell} data-align="left">
                Cards
              </th>
              <td className={tableStyles.cell} data-align="right">
                {dollars(debts.cards_owed.minor)}
              </td>
              <td className={tableStyles.cell} />
              <td className={tableStyles.cell} />
              <td className={tableStyles.cell} />
              <td className={tableStyles.cell} />
            </tr>
          </tfoot>
        </table>
      </div>
    </Panel>
  );
}

export function DebtsScreen({ debts }: DebtsScreenProps) {
  if (debts.loans.length === 0 && debts.cards.length === 0) {
    return (
      <Panel title="Debts">
        <p>No loans or credit cards yet.</p>
      </Panel>
    );
  }
  return (
    <div className={styles.stack}>
      {debts.loans.map((loan) => (
        <LoanSection key={loan.id} loan={loan} />
      ))}
      {debts.cards.length > 0 && <Cards debts={debts} />}
    </div>
  );
}
