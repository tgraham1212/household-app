// Cash flow, Calendar (requirements 11.16 and 11.29 to 11.31): the figures across the
// top; one month's days with their spending split by group, money in and bills due,
// beside the chosen day's transactions by group; and the spending added up by day
// against a usual month. The month is chosen with the stepper in the header
// (CalendarStepper).

import { useState } from "react";

import type { Amount, CalendarMonth, CalendarTransaction } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { TrendChart } from "../charts/TrendChart";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { MonthStepper } from "../components/MonthStepper";
import { Panel } from "../components/Panel";
import { formatMoney } from "../format/money";
import { colorVar } from "../charts/theme";
import type { ColorToken } from "../tokens/tokens";
import { cashFlowColour } from "./cashFlowColours";
import { moneyFormats, monthLong, monthShort } from "./cashFlowParts";
import styles from "./CalendarScreen.module.css";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const WEEKDAYS_LONG = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const MONTHS_LONG = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

/** Spending still to sort has no group, so it takes the muted colour the Year grid's "Other" takes. */
const TO_SORT_COLOUR: ColorToken = "mark-muted";

export interface CalendarScreenProps {
  month: CalendarMonth;
  /** The day chosen at first, for a story or test; by default the latest day with a transaction. */
  chosenOn?: string;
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

function parts(iso: string): { year: number; month: number; day: number } {
  const [year, month, day] = iso.split("-").map(Number);
  return { year, month, day };
}

function weekday(iso: string): number {
  const { year, month, day } = parts(iso);
  return new Date(year, month - 1, day).getDay();
}

/** "Saturday 5 December". */
function dayLong(iso: string): string {
  const { month, day } = parts(iso);
  return `${WEEKDAYS_LONG[weekday(iso)]} ${day} ${MONTHS_LONG[month - 1]}`;
}

/** "Wed 2 Dec". */
function dayShort(iso: string): string {
  return `${WEEKDAYS[weekday(iso)]} ${parts(iso).day} ${monthShort(iso.slice(0, 7))}`;
}

/** The days in rows of 7 from Sunday, with blanks before the 1st and after the last day. */
function weeks(days: Day[]): (Day | null)[][] {
  const cells: (Day | null)[] = [...Array<null>(weekday(days[0].on)).fill(null), ...days];
  while (cells.length % 7 !== 0) cells.push(null);
  return Array.from({ length: cells.length / 7 }, (_, row) => cells.slice(row * 7, row * 7 + 7));
}

function total(amounts: Amount[]): number {
  return amounts.reduce((sum, amount) => sum + amount.minor, 0);
}

/** The latest day of the month with any transaction; with none, the last day counted. */
function firstChosen(month: CalendarMonth): string {
  const latest = month.transactions.map((transaction) => transaction.posted_on).sort().pop();
  return latest ?? month.through;
}

interface Part {
  key: string;
  colour: ColorToken;
  minor: number;
}

/** A day's bar: its spending group by group in the owner's order, then what is still to sort. */
function barParts(day: Day, month: CalendarMonth): Part[] {
  const found: Part[] = day.groups.map((group) => ({
    key: `group-${group.group_id}`,
    colour: cashFlowColour(month.groups.findIndex((each) => each.id === group.group_id)),
    minor: group.spent.minor,
  }));
  found.push({ key: "to-sort", colour: TO_SORT_COLOUR, minor: day.to_sort.minor });
  return found.filter((part) => part.minor > 0);
}

interface Section {
  key: string;
  /** The heading: a group's name, "To sort", "Money in" or "Not counted: transfers". */
  name: string;
  colour: ColorToken | null;
  rows: CalendarTransaction[];
  /** Counted at its heading as a subtotal, or not at all. */
  subtotal: boolean;
}

/** The chosen day's transactions in the order of requirement 11.29. */
function sections(day: CalendarTransaction[], month: CalendarMonth): Section[] {
  const spending = day.filter((transaction) => transaction.counts_as === "spending");
  const found: Section[] = [];
  month.groups.forEach((group, place) => {
    const rows = spending.filter((transaction) => transaction.group_id === group.id);
    if (rows.length > 0) found.push({ key: `group-${group.id}`, name: group.name, colour: cashFlowColour(place), rows, subtotal: true });
  });
  const known = new Set(month.groups.map((group) => group.id));
  const other = spending.filter((transaction) => transaction.group_id !== null && !known.has(transaction.group_id));
  if (other.length > 0) found.push({ key: "other", name: "Other", colour: cashFlowColour(99), rows: other, subtotal: true });
  const toSort = spending.filter((transaction) => transaction.group_id === null);
  if (toSort.length > 0) found.push({ key: "to-sort", name: "To sort", colour: TO_SORT_COLOUR, rows: toSort, subtotal: true });
  const income = day.filter((transaction) => transaction.counts_as === "income");
  if (income.length > 0) found.push({ key: "income", name: "Money in", colour: null, rows: income, subtotal: true });
  const transfers = day.filter((transaction) => transaction.counts_as === "not_counted");
  if (transfers.length > 0) found.push({ key: "transfers", name: "Not counted: transfers", colour: null, rows: transfers, subtotal: false });
  return found;
}

function DayList({ month, on }: { month: CalendarMonth; on: string }) {
  const currency = month.total.currency;
  const day = month.transactions.filter((transaction) => transaction.posted_on === on);
  const spent = month.days.find((each) => each.on === on)?.spent.minor ?? 0;
  const count = day.length;
  return (
    <div data-day-list="">
      <Panel title={dayLong(on)} note={count > 0 ? `${count} ${count === 1 ? "transaction" : "transactions"}, by group` : undefined}>
        {count === 0 ? (
          <p className={styles.empty}>No transactions this day.</p>
        ) : (
          <table className={styles.list}>
            <thead>
              <tr>
                <th scope="col">Description</th>
                <th scope="col">Category</th>
                <th scope="col" className={styles.right}>
                  Amount
                </th>
              </tr>
            </thead>
            <tbody>
              {sections(day, month).flatMap((section) => [
                <tr key={section.key} className={styles.heading} data-heading={section.name} data-quiet={section.colour === null && !section.subtotal || undefined}>
                  <th scope="rowgroup" colSpan={2}>
                    {section.colour && (
                      <span className={styles.swatch} data-color={section.colour} style={{ background: colorVar(section.colour) }} aria-hidden="true" />
                    )}
                    {section.name}
                  </th>
                  <td className={styles.right}>
                    {section.subtotal && <Money minor={total(section.rows.map((row) => row.amount ?? { minor: 0, currency }))} currency={currency} />}
                  </td>
                </tr>,
                ...section.rows.map((row) => (
                  <tr key={row.id}>
                    <td>{row.description}</td>
                    <td className={styles.category}>{row.category?.name ?? "to sort"}</td>
                    <td className={styles.right}>{row.amount && <Money minor={row.amount.minor} currency={row.amount.currency} />}</td>
                  </tr>
                )),
              ])}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row" colSpan={2}>
                  Spent
                </th>
                <td className={styles.right}>
                  <Money minor={spent === 0 ? 0 : -spent} currency={currency} />
                </td>
              </tr>
            </tfoot>
          </table>
        )}
      </Panel>
    </div>
  );
}

export function CalendarScreen({ month, chosenOn }: CalendarScreenProps) {
  const currency = month.total.currency;
  const title = monthLong(month.month);
  const [chosenAt, setChosenAt] = useState<{ month: string; on: string } | null>(
    chosenOn ? { month: chosenOn.slice(0, 7), on: chosenOn } : null,
  );
  const chosen = chosenAt && chosenAt.month === month.month ? chosenAt.on : firstChosen(month);

  const soFar = month.today.startsWith(month.month);
  const counted = month.days.filter((day) => day.on <= month.through);
  const throughDay = parts(month.through).day;

  let running = 0;
  const addedUp = counted.map((day) => {
    running += day.spent.minor;
    return { label: String(parts(day.on).day), value: running };
  });
  const usualLine = month.usual_to_day
    ? { name: "usual month", points: month.days.map((day, index) => ({ label: String(parts(day.on).day), value: month.usual_to_day![index].minor })) }
    : undefined;

  const biggest = counted.reduce<Day | null>((best, day) => (best === null || day.spent.minor > best.spent.minor ? day : best), null);
  const due = month.days.reduce((sum, day) => sum + day.due, 0);
  const range = `1 to ${throughDay} ${monthShort(month.month)}`;
  const figures = [
    { label: soFar ? "Spent so far" : "Spent", value: <Money minor={month.total.minor} currency={currency} />, note: range },
    ...(month.usual_month && month.usual_to_day
      ? [
          {
            label: "Usual by now",
            value: <Money minor={month.usual_to_day[throughDay - 1].minor} currency={currency} />,
            note: `a usual month ${formatMoney(month.usual_month.minor, currency)}`,
          },
        ]
      : []),
    {
      label: "Biggest day",
      value: <Money minor={biggest?.spent.minor ?? 0} currency={currency} />,
      note: biggest && biggest.spent.minor > 0 ? dayShort(biggest.on) : "no spending",
    },
    ...(month.still_to_come
      ? [
          {
            label: "Still to come",
            value: <Money minor={month.still_to_come.minor} currency={currency} />,
            note: `${due} due to ${parts(month.days[month.days.length - 1].on).day} ${monthShort(month.month)}`,
          },
        ]
      : []),
  ];

  return (
    <div className={styles.stack}>
      <FigureRow figures={figures} />
      <div className={styles.layout}>
        <div className={styles.main}>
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
                  const held = week.filter((day): day is Day => day !== null && day.on <= month.through);
                  return (
                    <tr key={week.find((day) => day !== null)!.on}>
                      {week.map((day, index) => {
                        if (day === null) return <td key={`blank-${index}`} className={styles.blank} />;
                        const counts = day.on <= month.through;
                        const bar = counts ? barParts(day, month) : [];
                        const items = month.transactions.filter((transaction) => transaction.posted_on === day.on).length;
                        const picked = day.on === chosen;
                        const tag =
                          day.income.minor > 0
                            ? ({ kind: "in", text: `+${formatMoney(day.income.minor, currency)} in` } as const)
                            : day.due > 0
                              ? ({ kind: "due", text: `${day.due} due` } as const)
                              : picked && items > 0
                                ? ({ kind: "items", text: `${items} ${items === 1 ? "item" : "items"}` } as const)
                                : null;
                        return (
                          <td key={day.on} className={styles.day} data-day={day.on} data-later={!counts || undefined}>
                            <button
                              type="button"
                              className={styles.pick}
                              aria-pressed={picked}
                              onClick={() => setChosenAt({ month: month.month, on: day.on })}
                            >
                              <span className={styles.top}>
                                <span className={styles.number}>{parts(day.on).day}</span>
                                {counts && (
                                  <span className={styles.spent} data-none={day.spent.minor === 0 || undefined}>
                                    <Money minor={day.spent.minor} currency={day.spent.currency} />
                                  </span>
                                )}
                              </span>
                              {bar.length > 0 && (
                                <span className={styles.bar} aria-hidden="true">
                                  {bar.map((part) => (
                                    <span
                                      key={part.key}
                                      className={styles.part}
                                      data-part=""
                                      data-color={part.colour}
                                      style={{ flexGrow: part.minor, background: colorVar(part.colour) }}
                                    />
                                  ))}
                                </span>
                              )}
                              {tag && (
                                <span className={styles.tag} data-kind={tag.kind}>
                                  {tag.text}
                                </span>
                              )}
                            </button>
                          </td>
                        );
                      })}
                      <td className={styles.week}>
                        {held.length > 0 && <Money minor={total(held.map((day) => day.spent))} currency={currency} />}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </Panel>
          {addedUp.length > 1 && (
            <Panel title="Added up by day" note={usualLine ? "against a usual month" : "Not yet a whole month of history."}>
              <ChartBox height={190} fallbackWidth={520} grow="window">
                {(size) => (
                  <TrendChart
                    title={`Spending added up by day, ${title}`}
                    seriesName="Spent so far"
                    points={addedUp}
                    reference={usualLine}
                    labelEvery={7}
                    {...size}
                    {...moneyFormats(currency)}
                  />
                )}
              </ChartBox>
            </Panel>
          )}
        </div>
        <DayList month={month} on={chosen} />
      </div>
    </div>
  );
}
