// Projections › Long term (requirements 14.11 to 14.18; docs/projections.md; mock-up round 5 B):
// where net worth is heading over 5, 10 or 20 years. The figures for today and 5, 10 and 20
// years with their range; net worth as a line with low and high lines; the assumptions used
// in one line; each part on its own small chart, all on one scale; and the table of the parts
// with today's dollars under each figure.

import { useState } from "react";

import type { Amount, LongTerm, LongTermPart } from "../api/client";
import { RangeLine, rangeTicks } from "../charts/RangeLine";
import { ChartBox } from "../charts/ChartBox";
import { Button } from "../components/Button";
import tableStyles from "../components/DataTable.module.css";
import { FigureRow, type Figure } from "../components/FigureRow";
import { Panel } from "../components/Panel";
import { WordChoice } from "../components/WordChoice";
import { MINUS } from "../format/money";
import { colorVar } from "../charts/theme";
import type { ColorToken } from "../tokens/tokens";
import { ZillowCredit } from "./NetWorthScreen";
import { dollars, thousands } from "./investmentParts";
import notes from "./investments.module.css";
import styles from "./LongTermScreen.module.css";

export interface LongTermScreenProps {
  longTerm: LongTerm;
  /** Go to Settings › Assumptions. Without it the screen offers no link. */
  onOpenAssumptions?: () => void;
}

type Horizon = 5 | 10 | 20;

const HORIZONS: { id: string; years: Horizon; name: string }[] = [
  { id: "5Y", years: 5, name: "5 years" },
  { id: "10Y", years: 10, name: "10 years" },
  { id: "20Y", years: 20, name: "20 years" },
];

/** The parts, in the order the charts and the table give them, each with its mark's colour. */
const PARTS: { part: LongTermPart; name: string; color: ColorToken }[] = [
  { part: "cash", name: "Cash", color: "category-5" },
  { part: "investments", name: "Investments", color: "category-2" },
  { part: "retirement", name: "Retirement", color: "category-1" },
  { part: "homes", name: "Homes", color: "category-3" },
  { part: "debts", name: "Loans", color: "mark-muted" },
  { part: "other", name: "Other", color: "category-6" },
];

const CHARTED = PARTS.slice(0, 5);

/** A figure for the tight places: $520k, or $1.2M from a million. */
export function compact(minor: number): string {
  const whole = Math.round(Math.abs(minor) / 100);
  if (whole < 999500) return thousands(minor);
  return `${minor < 0 ? MINUS : ""}$${Math.round(whole / 100000) / 10}M`;
}

type Point = LongTerm["points"][number];
type Series = "expected" | "low" | "high" | "today_dollars";

/** A part's figures, for a chart. Loans are drawn as what is owed, so the five share one scale. */
function seriesOf(points: readonly Point[], part: LongTermPart, which: Series): number[] {
  const owed = part === "debts";
  const flip = owed && which === "low" ? "high" : owed && which === "high" ? "low" : which;
  return points.map((point) => (owed ? -1 : 1) * point.parts[part][flip].minor);
}

const yearOf = (point: Point) => point.on.slice(0, 4);
const yearsWord = (years: number) => `${years} ${years === 1 ? "year" : "years"}`;

function labelsEvery(horizon: Horizon, labels: readonly string[]): string[] {
  const step = horizon <= 5 ? 1 : horizon <= 10 ? 2 : 5;
  return labels.filter((_, index) => index % step === 0);
}

function Figures({ longTerm }: { longTerm: LongTerm }) {
  const at = (years: number) => longTerm.points.find((point) => point.years === years);
  const figures: Figure[] = [];
  const today = at(0);
  if (today) figures.push({ label: "Net worth today", value: compact(today.net_worth.expected.minor) });
  for (const years of [5, 10, 20]) {
    const point = at(years);
    if (!point) continue;
    figures.push({
      label: `In ${years} years`,
      value: compact(point.net_worth.expected.minor),
      note: `${compact(point.net_worth.low.minor)} to ${compact(point.net_worth.high.minor)}`,
    });
  }
  if (longTerm.mortgage_paid_off) {
    figures.push({ label: "Mortgage paid off", value: longTerm.mortgage_paid_off.slice(0, 4), note: "on its schedule" });
  }
  if (longTerm.cash_below_zero !== null) {
    const point = at(longTerm.cash_below_zero);
    figures.push({
      label: "Cash below zero",
      value: point ? yearOf(point) : String(Number(longTerm.today.slice(0, 4)) + longTerm.cash_below_zero),
      note: `in ${yearsWord(longTerm.cash_below_zero)}`,
    });
  }
  return <FigureRow figures={figures} />;
}

function NetWorthChart({ longTerm, points, horizon }: { longTerm: LongTerm; points: Point[]; horizon: Horizon }) {
  const labels = points.map(yearOf);
  const series = (which: Series) => points.map((point) => point.net_worth[which].minor);
  const paid = longTerm.mortgage_paid_off?.slice(0, 4);
  return (
    <Panel title="Net worth">
      <ChartBox height={300} fallbackWidth={820} grow="row">
        {(size) => (
          <RangeLine
            title={`Net worth over ${horizon} years`}
            labels={labels}
            expected={series("expected")}
            low={series("low")}
            high={series("high")}
            todayDollars={series("today_dollars")}
            labelsShown={labelsEvery(horizon, labels)}
            formatTick={compact}
            formatValue={dollars}
            marker={paid && labels.includes(paid) ? { at: paid, text: "mortgage paid off" } : undefined}
            {...size}
          />
        )}
      </ChartBox>
    </Panel>
  );
}

/** The assumptions the answer used, in one line, with the way to change them. */
function Assumptions({ longTerm, onOpen }: { longTerm: LongTerm; onOpen?: () => void }) {
  const { assumptions: used, contributions, usual } = longTerm;
  const sentences = [
    `Market return a year: ${used.return_low}% low, ${used.return_expected}% expected, ${used.return_high}% high.`,
    `Income rises ${used.raise}% a year.`,
    `Inflation ${used.inflation}%.`,
    usual ? "Spending is your usual month, held level." : "Not yet a whole month of history to project from.",
    usual && `Putting in ${dollars(contributions.investments.minor)} to investments and ${dollars(contributions.retirement.minor)} to retirement a year.`,
    used.left_over === "cash" ? "Money left over stays in cash." : "Money left over goes to investments.",
  ].filter(Boolean);
  return (
    <Panel title="Assumptions">
      <p className={styles.assumptions}>{sentences.join(" ")}</p>
      {onOpen && (
        <Button kind="link" onClick={onOpen}>
          Change in Settings
        </Button>
      )}
    </Panel>
  );
}

function PartChart({
  name,
  color,
  part,
  points,
  ticks,
  longTerm,
}: {
  name: string;
  color: ColorToken;
  part: LongTermPart;
  points: Point[];
  ticks: number[];
  longTerm: LongTerm;
}) {
  const labels = points.map(yearOf);
  const owed = part === "debts";
  const sign = owed ? -1 : 1;
  const expected = seriesOf(points, part, "expected");
  const paid = longTerm.mortgage_paid_off?.slice(0, 4);
  const today = points[0].parts[part].expected.minor;
  return (
    <div className={styles.part}>
      <div className={styles.partHead}>
        <span className={styles.swatch} style={{ background: colorVar(color) }} />
        <span className={styles.partName}>{name}</span>
        <span className={`${styles.partToday} figures`}>{compact(today)} today</span>
      </div>
      <ChartBox height={150} fallbackWidth={232}>
        {(size) => (
          <RangeLine
            compact
            title={`${name} over ${points[points.length - 1].years} years`}
            labels={labels}
            expected={expected}
            low={seriesOf(points, part, "low")}
            high={seriesOf(points, part, "high")}
            todayDollars={seriesOf(points, part, "today_dollars")}
            ticks={ticks}
            color={color}
            formatTick={(value) => compact(sign * value)}
            formatValue={(value) => dollars(sign * value)}
            endLabel={!owed || expected[expected.length - 1] > 0}
            marker={owed && paid && labels.includes(paid) ? { at: paid, text: `paid off ${paid}` } : undefined}
            {...size}
          />
        )}
      </ChartBox>
    </div>
  );
}

function EachPart({ longTerm, points }: { longTerm: LongTerm; points: Point[] }) {
  const ticks = rangeTicks(
    CHARTED.flatMap(({ part }) => (["expected", "low", "high"] as const).map((which) => seriesOf(points, part, which))),
  );
  return (
    <Panel title="Each part" note="one scale; investments and retirement are before tax">
      <div className={styles.parts}>
        {CHARTED.map(({ part, name, color }) => (
          <PartChart key={part} part={part} name={name} color={color} points={points} ticks={ticks} longTerm={longTerm} />
        ))}
      </div>
    </Panel>
  );
}

const COLUMNS = [
  { years: 0, heading: "Today" },
  { years: 5, heading: "In 5 years" },
  { years: 10, heading: "In 10 years" },
  { years: 20, heading: "In 20 years" },
];

function ByPart({ longTerm }: { longTerm: LongTerm }) {
  const columns = COLUMNS.flatMap(({ years, heading }) => {
    const point = longTerm.points.find((candidate) => candidate.years === years);
    return point ? [{ years, heading, point }] : [];
  });
  // Other is left out while it is nothing at every point.
  const rows = PARTS.filter(
    ({ part }) => part !== "other" || longTerm.points.some((point) => point.parts.other.expected.minor !== 0),
  );
  const first = longTerm.points[0];

  const figure = (amount: Amount, today: Amount, part: LongTermPart) => {
    if (part === "debts" && amount.minor === 0 && today.minor !== 0) {
      return <span className={notes.quiet}>paid off</span>;
    }
    return compact(amount.minor);
  };

  return (
    <Panel title="By part" note="expected, with today's dollars beneath">
      <div className={styles.scroll}>
        <table className={tableStyles.table}>
          <caption className={tableStyles.caption}>Each part of net worth today and ahead</caption>
          <thead>
            <tr>
              <th scope="col" className={tableStyles.heading} data-align="left">
                <span className={tableStyles.unseen}>Part</span>
              </th>
              {columns.map(({ heading }) => (
                <th key={heading} scope="col" className={tableStyles.heading} data-align="right">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ part, name, color }) => (
              <tr key={part} className={tableStyles.row}>
                <th scope="row" className={tableStyles.cell} data-align="left">
                  <span className={styles.swatch} style={{ background: colorVar(color) }} />
                  {name}
                </th>
                {columns.map(({ years, point }) => (
                  <td key={years} className={tableStyles.cell} data-align="right">
                    {figure(point.parts[part].expected, first.parts[part].expected, part)}
                    {years > 0 && point.parts[part].expected.minor !== 0 && (
                      <span className={`${styles.below} figures`}>{compact(point.parts[part].today_dollars.minor)}</span>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr data-total="true">
              <th scope="row" className={tableStyles.cell} data-align="left">
                Net worth
              </th>
              {columns.map(({ years, point }) => (
                <td key={years} className={tableStyles.cell} data-align="right">
                  {compact(point.net_worth.expected.minor)}
                  {years > 0 && (
                    <span className={`${styles.below} figures`}>{compact(point.net_worth.today_dollars.minor)}</span>
                  )}
                </td>
              ))}
            </tr>
          </tfoot>
        </table>
      </div>
      {(longTerm.held.length > 0 || longTerm.zillow) && (
        <div>
          {longTerm.held.length > 0 && (
            <ul className={notes.notes} aria-label="Held at today's value">
              {longTerm.held.map(({ name, why }) => (
                <li key={name}>
                  {why === "no_growth"
                    ? `${name} is held at today's value: it has no growth figures.`
                    : `${name} is held at today's balance: it has no payment schedule.`}
                </li>
              ))}
            </ul>
          )}
          {longTerm.zillow && <ZillowCredit />}
        </div>
      )}
    </Panel>
  );
}

export function LongTermScreen({ longTerm, onOpenAssumptions }: LongTermScreenProps) {
  const [horizon, setHorizon] = useState<Horizon>(20);
  if (longTerm.points.length === 0) {
    return <Panel title="Long term">{<p>Nothing to project yet.</p>}</Panel>;
  }
  const points = longTerm.points.filter((point) => point.years <= horizon);
  return (
    <div className={notes.stack}>
      <div className={styles.controls}>
        <WordChoice
          label="How far ahead"
          options={HORIZONS.map(({ id, name }) => ({ id, word: id, name }))}
          value={HORIZONS.find(({ years }) => years === horizon)?.id ?? "20Y"}
          onChange={(id) => setHorizon(HORIZONS.find((choice) => choice.id === id)?.years ?? 20)}
        />
      </div>
      <Figures longTerm={longTerm} />
      <div className={styles.top}>
        <NetWorthChart longTerm={longTerm} points={points} horizon={horizon} />
        <Assumptions longTerm={longTerm} onOpen={onOpenAssumptions} />
      </div>
      <EachPart longTerm={longTerm} points={points} />
      <ByPart longTerm={longTerm} />
    </div>
  );
}
