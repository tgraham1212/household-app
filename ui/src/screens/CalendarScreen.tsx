// Cash flow, Calendar (requirement 11.16): one month's spending on each day,
// set out in weeks from Sunday with each week's total beside it, the month's
// total once, and the spending added up by day. The month is chosen with the
// stepper in the header (CalendarStepper).

import type { Amount, CalendarMonth } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { TrendChart } from "../charts/TrendChart";
import { Money } from "../components/Money";
import { MonthStepper } from "../components/MonthStepper";
import { Panel } from "../components/Panel";
import { moneyFormats, monthLong } from "./cashFlowParts";
import styles from "./CalendarScreen.module.css";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export interface CalendarScreenProps {
  month: CalendarMonth;
}

/** The month before or after, for the header. Months after today's, or before the history begins, cannot be chosen. */
export function CalendarStepper({ month, onChoose }: { month: CalendarMonth; onChoose: (month: string) => void }) {
  const firstHeld = month.history_begins_on?.slice(0, 7) ?? null;
  const thisMonth = month.today.slice(0, 7);
  const before = month.before !== null && (firstHeld === null || month.before >= firstHeld) ? month.before : null;
  const after = month.after !== null && month.after <= thisMonth ? month.after : null;
  return (
    <MonthStepper
      label={monthLong(month.month)}
      onPrevious={() => before && onChoose(before)}
      onNext={() => after && onChoose(after)}
      previousDisabled={before === null}
      nextDisabled={after === null}
    />
  );
}

type Day = CalendarMonth["days"][number];

function weekday(iso: string): number {
  const [year, number, day] = iso.split("-").map(Number);
  return new Date(year, number - 1, day).getDay();
}

/** The days in rows of 7 from Sunday, with blanks before the 1st and after the last day. */
function weeks(days: Day[]): (Day | null)[][] {
  const cells: (Day | null)[] = [...Array<null>(weekday(days[0].on)).fill(null), ...days];
  while (cells.length % 7 !== 0) cells.push(null);
  return Array.from({ length: cells.length / 7 }, (_, row) => cells.slice(row * 7, row * 7 + 7));
}

function sum(amounts: Amount[], currency: string): Amount {
  return { minor: amounts.reduce((total, amount) => total + amount.minor, 0), currency };
}

export function CalendarScreen({ month }: CalendarScreenProps) {
  const currency = month.total.currency;
  const title = monthLong(month.month);
  const soFar = month.today.startsWith(month.month);
  const past = month.days.filter((day) => day.on <= month.today);

  let running = 0;
  const addedUp = past.map((day) => {
    running += day.spent.minor;
    return { label: String(Number(day.on.slice(8))), value: running };
  });

  return (
    <div className={styles.layout}>
      <Panel
        title={title}
        note={
          <>
            {soFar ? "spent so far " : "spent "}
            <Money minor={month.total.minor} currency={currency} />
          </>
        }
      >
        <table className={styles.calendar}>
          <caption className="visually-hidden">Spending by day, {title}</caption>
          <thead>
            <tr>
              {WEEKDAYS.map((name) => (
                <th key={name} scope="col" className={styles.weekday}>
                  {name}
                </th>
              ))}
              <th scope="col" className={styles.weekday} data-week="true">
                Week
              </th>
            </tr>
          </thead>
          <tbody>
            {weeks(month.days).map((week) => {
              const held = week.filter((day): day is Day => day !== null && day.on <= month.today);
              return (
                <tr key={week.find((day) => day !== null)!.on}>
                  {week.map((day, index) =>
                    day === null ? (
                      <td key={`blank-${index}`} className={styles.blank} />
                    ) : (
                      <td key={day.on} className={styles.day} data-day={day.on} data-later={day.on > month.today || undefined}>
                        <span className={styles.number}>{Number(day.on.slice(8))}</span>
                        {day.on <= month.today && (
                          <span className={styles.spent} data-none={day.spent.minor === 0 || undefined}>
                            <Money minor={day.spent.minor} currency={day.spent.currency} />
                          </span>
                        )}
                      </td>
                    ),
                  )}
                  <td className={styles.week}>
                    {held.length > 0 && <Money minor={sum(held.map((day) => day.spent), currency).minor} currency={currency} />}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </Panel>
      {addedUp.length > 1 && (
        <Panel title="Added up by day" note={soFar ? `to ${Number(month.today.slice(8))} ${title}` : title}>
          <ChartBox height={240} fallbackWidth={420}>
            {(size) => (
              <TrendChart
                title={`Spending added up by day, ${title}`}
                seriesName="Spent so far"
                points={addedUp}
                labelEvery={7}
                {...size}
                {...moneyFormats(currency)}
              />
            )}
          </ChartBox>
        </Panel>
      )}
    </div>
  );
}
