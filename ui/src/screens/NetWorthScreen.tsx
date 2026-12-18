// Assets, Net worth (requirements 13.24 to 13.28 and 13.16; mock-up round 5 A).
// The period's figures; net worth at each month end as a line whose axis starts
// near the figures; what moved it each month; and each kind at 5 month ends.
// The stretch estimated before the first known figures is drawn dashed, its parts named by
// one key under the line (13.28, round 9 B); the Zillow credit follows when a home value
// uses its index.

import { type KeyboardEvent, useId, useState } from "react";

import type { HeldPart, NetWorth, NetWorthPeriod } from "../api/client";
import { MonthParts } from "../charts/MonthParts";
import { endLabelRoom, NetWorthLine } from "../charts/NetWorthLine";
import { shortMonth } from "../charts/theme";
import { ChartBox } from "../charts/ChartBox";
import tableStyles from "../components/DataTable.module.css";
import { FigureRow } from "../components/FigureRow";
import { Panel } from "../components/Panel";
import { PeriodChoice } from "../components/PeriodChoice";
import { formatDay } from "../format/dates";
import { netWorthPartColors } from "../tokens/tokens";
import styles from "./investments.module.css";
import keyStyles from "./NetWorthScreen.module.css";
import { dollars, percentText, SignedMoney, thousands } from "./investmentParts";

export interface NetWorthScreenProps {
  netWorth: NetWorth;
}

export const NET_WORTH_PERIODS: readonly { id: NetWorthPeriod; name: string }[] = [
  { id: "1Y", name: "1 year" },
  { id: "2Y", name: "2 years" },
  { id: "All", name: "All of it" },
];

const PERIOD_WORDS: Record<NetWorthPeriod, string> = { "1Y": "1 year", "2Y": "2 years", All: "all of it" };

/** The views row: 1Y, 2Y or All. */
export function NetWorthChoice({ value, onChange }: { value: NetWorthPeriod; onChange: (period: NetWorthPeriod) => void }) {
  return <PeriodChoice value={value} onChange={onChange} periods={NET_WORTH_PERIODS} />;
}

/** The line "Home values: Zillow" (13.16), shown wherever a value follows Zillow's index. */
export function ZillowCredit() {
  return <p className={styles.notes}>Home values: Zillow</p>;
}

/** A home held at today's value for lack of an index, in a sentence (13.28). */
export function heldText({ name }: HeldPart): string {
  return `${name} is at today's value throughout: its ZIP code has no index.`;
}

/** An account or loan held at its earliest balance, as the key's box lists it. */
export function heldEntry({ name, worked_out_from: from }: HeldPart): string {
  return from === null ? `${name}, throughout` : `${name}, before ${formatDay(from)}`;
}

/** The day every balance is known from: the latest first worked-out day of the accounts and
 * loans held. Parts held throughout and homes do not move it (design Decision 4). */
export function heldUntil(held: readonly HeldPart[]): string | undefined {
  const days = held.flatMap((part) => (part.kind !== "property" && part.worked_out_from ? [part.worked_out_from] : []));
  return days.length > 0 ? days.reduce((latest, day) => (day > latest ? day : latest)) : undefined;
}

/** The key under the line: it opens a box naming the parts held, on pointing, focus or a
 * press, and closes on Escape, on leaving, or on a second press (design Decision 5). */
function HeldKey({ parts }: { parts: readonly HeldPart[] }) {
  const id = useId();
  const [state, setState] = useState({ pinned: false, hovered: false, focused: false, dismissed: false });
  const open = !state.dismissed && (state.pinned || state.hovered || state.focused);
  const change = (next: Partial<typeof state>) => setState((now) => ({ ...now, ...next }));
  return (
    <div
      className={keyStyles.key}
      onMouseEnter={() => change({ hovered: true, dismissed: false })}
      onMouseLeave={() => change({ hovered: false, pinned: false, dismissed: true })}
    >
      <svg className={keyStyles.dash} width="22" height="8" viewBox="0 0 22 8" aria-hidden="true">
        <line x1="0" y1="4" x2="22" y2="4" />
      </svg>
      <button
        type="button"
        className={keyStyles.keyButton}
        aria-expanded={open}
        aria-controls={id}
        onFocus={() => change({ focused: true, dismissed: false })}
        onBlur={() => change({ focused: false, pinned: false })}
        onClick={() => (open ? change({ pinned: false, dismissed: true }) : change({ pinned: true, dismissed: false }))}
        onKeyDown={(event: KeyboardEvent) => {
          if (event.key === "Escape") change({ pinned: false, dismissed: true });
        }}
      >
        Some accounts estimated before their first known figures
      </button>
      <div id={id} className={keyStyles.box} hidden={!open}>
        <p className={keyStyles.boxTitle}>Estimated before the first known figures</p>
        <ul className={keyStyles.list}>
          {parts.map((part) => (
            <li key={`${part.kind} ${part.name}`}>{heldEntry(part)}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Figures({ netWorth }: { netWorth: NetWorth }) {
  const since = shortMonth(netWorth.start.on);
  return (
    <FigureRow
      figures={[
        { label: "Net worth", value: thousands(netWorth.net_worth.minor), note: formatDay(netWorth.today) },
        {
          label: `Change, ${PERIOD_WORDS[netWorth.period]}`,
          value: <SignedMoney amount={netWorth.change} />,
          note: netWorth.change_percent === null ? `since ${since}` : `${percentText(netWorth.change_percent)} since ${since}`,
        },
        { label: "Saved", value: <SignedMoney amount={netWorth.saved} />, note: "income less spending" },
        { label: "Markets", value: <SignedMoney amount={netWorth.markets} />, note: "investments, after money put in" },
        { label: "Home values", value: <SignedMoney amount={netWorth.home_values} />, note: "homes held all month" },
      ]}
    />
  );
}

function Line({ netWorth }: { netWorth: NetWorth }) {
  const accounts = netWorth.held.filter((part) => part.kind !== "property");
  const homes = netWorth.held.filter((part) => part.kind === "property");
  const until = heldUntil(accounts);
  const heldOn = (day: string) =>
    accounts.filter(({ worked_out_from: from }) => from === null || day < from).map(({ name }) => name);
  return (
    <Panel title="Net worth" note="month ends">
      <div className={styles.stack}>
        <ChartBox height={260} fallbackWidth={1180} grow="window">
          {(size) => (
            <NetWorthLine
              title="Net worth at each month end"
              days={netWorth.month_ends.map(({ on }) => on)}
              values={netWorth.month_ends.map(({ net_worth }) => net_worth.minor)}
              heldUntil={until}
              heldOn={heldOn}
              formatTick={thousands}
              formatValue={thousands}
              {...size}
            />
          )}
        </ChartBox>
        {(netWorth.held.length > 0 || netWorth.zillow) && (
          <div>
            {accounts.length > 0 && <HeldKey parts={accounts} />}
            {homes.length > 0 && (
              <ul className={styles.notes} aria-label="Homes at today's value">
                {homes.map((part) => (
                  <li key={part.name}>{heldText(part)}</li>
                ))}
              </ul>
            )}
            {netWorth.zillow && <ZillowCredit />}
          </div>
        )}
      </div>
    </Panel>
  );
}

function Moved({ netWorth }: { netWorth: NetWorth }) {
  const { months } = netWorth;
  const homes = netWorth.table.rows.some((row) => row.kind === "property");
  const parts = [
    { name: "Saved", color: netWorthPartColors.saved, values: months.map(({ saved }) => saved.minor) },
    { name: "Markets", color: netWorthPartColors.markets, values: months.map(({ markets }) => markets.minor) },
    ...(homes
      ? [
          {
            name: "Home values",
            color: netWorthPartColors.home_values,
            values: months.map(({ home_values }) => home_values.minor),
          },
        ]
      : []),
  ];
  return (
    <Panel title="What moved it" note="each month">
      <ChartBox height={200} fallbackWidth={1180}>
        {(size) => (
          <MonthParts
            title="What moved net worth each month"
            days={months.map(({ on }) => on)}
            parts={parts}
            change={months.map(({ change }) => change.minor)}
            formatTick={thousands}
            formatValue={(minor) => dollars(minor, true)}
            {...size}
            right={endLabelRoom(thousands(netWorth.net_worth.minor))}
          />
        )}
      </ChartBox>
    </Panel>
  );
}

function ByKind({ netWorth }: { netWorth: NetWorth }) {
  const { table } = netWorth;
  const totals = table.on.map((_, column) =>
    table.rows.reduce((sum, row) => sum + (row.values[column]?.minor ?? 0), 0),
  );
  const change = totals[totals.length - 1] - totals[0];
  return (
    <Panel title="By kind" note="month ends">
      <div className={styles.scroll}>
        <table className={tableStyles.table}>
          <caption className={tableStyles.caption}>Each kind of asset and debt at month ends</caption>
          <thead>
            <tr>
              <th scope="col" className={tableStyles.heading} data-align="left" />
              {table.on.map((day) => (
                <th key={day} scope="col" className={tableStyles.heading} data-align="right">
                  {day === netWorth.today ? formatDay(day) : shortMonth(day)}
                </th>
              ))}
              <th scope="col" className={tableStyles.heading} data-align="right">
                Change
              </th>
            </tr>
          </thead>
          <tbody>
            {table.rows.map((row) => (
              <tr key={`${row.kind} ${row.label}`}>
                <th scope="row" className={tableStyles.cell} data-align="left">
                  {row.label}
                </th>
                {row.values.map((value, column) => (
                  <td key={table.on[column]} className={tableStyles.cell} data-align="right">
                    {value ? thousands(value.minor) : "–"}
                  </td>
                ))}
                <td className={tableStyles.cell} data-align="right">
                  {row.change ? <SignedMoney amount={row.change} /> : "–"}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr data-total="true">
              <th scope="row" className={tableStyles.cell} data-align="left">
                Net worth
              </th>
              {totals.map((total, column) => (
                <td key={table.on[column]} className={tableStyles.cell} data-align="right">
                  {thousands(total)}
                </td>
              ))}
              <td className={tableStyles.cell} data-align="right">
                <SignedMoney amount={{ minor: change, currency: netWorth.net_worth.currency }} />
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </Panel>
  );
}

export function NetWorthScreen({ netWorth }: NetWorthScreenProps) {
  return (
    <div className={styles.stack}>
      <Figures netWorth={netWorth} />
      <Line netWorth={netWorth} />
      <Moved netWorth={netWorth} />
      <ByKind netWorth={netWorth} />
    </div>
  );
}
