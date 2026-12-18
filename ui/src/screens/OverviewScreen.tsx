// The Overview (requirements 11.23 to 11.27): the chosen period at a glance.
// Figures across the top; net worth over time; spending by group against the
// usual for the period; the 10 latest transactions; and, for the month to
// date, what is still to come, or for longer periods, spending in each month
// against a usual month. The period itself is chosen in the header.

import { useEffect, useRef, useState } from "react";

import type { Amount, Overview, RecurringItem } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { ColumnsAgainstUsual } from "../charts/ColumnsAgainstUsual";
import { Sparkline } from "../charts/Sparkline";
import { TrendChart } from "../charts/TrendChart";
import { DataTable } from "../components/DataTable";
import { Change } from "../components/Change";
import { Checkbox } from "../components/Checkbox";
import type { CategoryGroupChoice } from "../components/CategorySelect";
import { FigureRow, type Figure } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatDay, formatShortDay } from "../format/dates";
import { formatMoney, formatWholeUnits, MINUS } from "../format/money";
import { cashFlowColour } from "./cashFlowColours";
import styles from "./OverviewScreen.module.css";
import { RHYTHM_WORDS, TransactionsTable } from "./views";

export interface OverviewScreenProps {
  overview: Overview;
  /** Called with a group's id when its name is clicked, to open it in By category. */
  onOpenGroup?: (groupId: number) => void;
  /** The owner's groups and categories, to change a transaction's category in place (11.38). */
  groups?: readonly CategoryGroupChoice[];
  /** How many other transactions an "every time" rule would change. */
  onReach?: (transactionId: number, categoryId: number) => Promise<number>;
  /** Save a category picked in the Transactions list: once, or every time for its vendor. */
  onSave?: (transactionId: number, categoryId: number, everyTime: boolean) => void;
}

const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "Sep", from YYYY-MM. */
function monthName(month: string): string {
  return MONTH_NAMES[Number(month.slice(5, 7)) - 1];
}

/** "Jan ’26", as the net worth chart labels its months. */
function monthWithYear(month: string): string {
  return `${monthName(month)} ’${month.slice(2, 4)}`;
}

/** An amount in whole units with its symbol: "$241,860", or "−$1,240". */
function wholeText({ minor, currency }: Amount): string {
  const zero = formatMoney(0, currency);
  const prefix = zero.slice(0, zero.indexOf("0"));
  const suffix = prefix === "" ? ` ${currency}` : "";
  const units = formatWholeUnits(Math.abs(minor), currency);
  const sign = minor < 0 && units !== "0" ? MINUS : "";
  return `${sign}${prefix}${units}${suffix}`;
}

/** "+$1,240" or "−$1,240", in whole units. */
function signedWhole(amount: Amount): string {
  return amount.minor > 0 ? `+${wholeText(amount)}` : wholeText(amount);
}

/** "+$2,850.00" or "−$65.00". */
function signedMoney({ minor, currency }: Amount): string {
  const text = formatMoney(Math.abs(minor), currency);
  return minor > 0 ? `+${text}` : minor < 0 ? `${MINUS}${text}` : text;
}

/** A figure in whole units, with the exact amount as its tooltip. */
function WholeMoney({ amount }: { amount: Amount }) {
  return (
    <span className="figures" title={formatMoney(amount.minor, amount.currency)}>
      {wholeText(amount)}
    </span>
  );
}

/** The period's days in words: "1 to 13 Dec", or "1 Jul to 13 Dec". */
function periodWords(startsOn: string, today: string): string {
  if (startsOn.slice(0, 4) !== today.slice(0, 4)) return `${formatDay(startsOn)} to ${formatDay(today)}`;
  if (startsOn.slice(0, 7) === today.slice(0, 7)) return `${Number(startsOn.slice(8))} to ${formatShortDay(today)}`;
  return `${formatShortDay(startsOn)} to ${formatShortDay(today)}`;
}

/** How long the period runs: "5 months and 13 days". */
function periodLength(startsOn: string, today: string): string {
  const months =
    (Number(today.slice(0, 4)) - Number(startsOn.slice(0, 4))) * 12 +
    Number(today.slice(5, 7)) -
    Number(startsOn.slice(5, 7));
  const days = Number(today.slice(8));
  const parts = [];
  if (months > 0) parts.push(`${months} ${months === 1 ? "month" : "months"}`);
  parts.push(`${days} ${days === 1 ? "day" : "days"}`);
  return parts.join(" and ");
}

/** Spending against its usual: a rise takes the loss colour. */
function SpendingChange({ spent, usual }: { spent: Amount; usual: Amount | null }) {
  if (usual === null || usual.minor === 0) return null;
  return <Change percent={((spent.minor - usual.minor) / usual.minor) * 100} riseIsLoss />;
}

function figuresFor(overview: Overview): Figure[] {
  const { net_worth: netWorth, today, starts_on: startsOn } = overview;
  const leftOut =
    overview.net_worth_left_out.length > 0 ? `leaves out ${overview.net_worth_left_out.join(", ")}` : null;
  const worth: Figure = {
    label: "Net worth",
    value: <WholeMoney amount={netWorth} />,
    chart: <Sparkline values={overview.net_worth_by_month.map((month) => month.net_worth.minor)} />,
    note: (
      <>
        {signedWhole(overview.net_worth_change)}{" "}
        {overview.period === "MTD" ? "this month" : `since ${formatShortDay(startsOn)}`}
        {leftOut && <span className={styles.leftOut}>{leftOut}</span>}
      </>
    ),
  };

  if (overview.period === "MTD") {
    const coming = (overview.coming_up ?? []).filter((item) => item.counts_as === "spending");
    const incomeToCome = overview.income_to_come;
    return [
      worth,
      { label: "Spent so far", value: <WholeMoney amount={overview.spent} />, note: periodWords(startsOn, today) },
      {
        label: "Still to come",
        value: overview.still_to_come ? <WholeMoney amount={overview.still_to_come} /> : "none",
        note: `${coming.length} ${coming.length === 1 ? "item" : "items"}`,
      },
      {
        label: "Usual month",
        value: overview.usual_month ? <WholeMoney amount={overview.usual_month} /> : "not yet",
        note:
          overview.usual_month === null
            ? "no whole month of history yet"
            : `median of ${overview.usual_rests_on} ${overview.usual_rests_on === 1 ? "month" : "months"}`,
      },
      {
        label: "Income so far",
        value: <WholeMoney amount={overview.income} />,
        note:
          incomeToCome && incomeToCome.minor > 0 ? (
            <>
              <WholeMoney amount={incomeToCome} /> still to come
            </>
          ) : undefined,
      },
      {
        label: "Left at month end",
        value: overview.left_at_month_end ? <WholeMoney amount={overview.left_at_month_end} /> : "not known",
        note: "expected",
      },
    ];
  }

  const share =
    overview.income.minor > 0 ? Math.round((overview.saved.minor / overview.income.minor) * 1000) / 10 : null;
  return [
    worth,
    {
      label: "Spent",
      value: <WholeMoney amount={overview.spent} />,
      note: overview.usual_period ? (
        <>
          <SpendingChange spent={overview.spent} usual={overview.usual_period} /> against usual
        </>
      ) : undefined,
    },
    {
      label: "Usual for the period",
      value: overview.usual_period ? <WholeMoney amount={overview.usual_period} /> : "not yet",
      note: overview.usual_period ? periodLength(startsOn, today) : "no whole month of history yet",
    },
    { label: "Income", value: <WholeMoney amount={overview.income} />, note: periodWords(startsOn, today) },
    {
      label: "Saved",
      value: <WholeMoney amount={overview.saved} />,
      note: share === null ? undefined : `${share.toFixed(1)}% of income`,
    },
  ];
}

interface GroupRow {
  key: string;
  name: string;
  colour: string | null;
  id: number | null;
  spent: Amount;
  usual: Amount | null;
}

function GroupsPanel({ overview, onOpenGroup }: OverviewScreenProps) {
  const rows: GroupRow[] = overview.groups
    .map((group, position) => ({
      key: String(group.id),
      name: group.name,
      colour: `var(--color-${cashFlowColour(position)})`,
      id: group.id,
      spent: group.spent,
      usual: group.usual,
    }))
    .filter((row) => row.spent.minor !== 0 || (row.usual?.minor ?? 0) !== 0);
  if (overview.to_sort_spent.minor !== 0) {
    rows.push({ key: "to-sort", name: "To sort", colour: null, id: null, spent: overview.to_sort_spent, usual: null });
  }
  const mtd = overview.period === "MTD";
  return (
    <Panel title="Spending by group" note={`${periodWords(overview.starts_on, overview.today)} against usual`}>
      <DataTable
        caption="Spending by group against the usual for the period"
        rows={rows}
        rowKey={(row) => row.key}
        onRowClick={onOpenGroup ? (row) => row.id !== null && onOpenGroup(row.id) : undefined}
        columns={[
          {
            id: "group",
            header: "Group",
            rowHeader: true,
            cell: (row) => (
              <span className={styles.groupName}>
                <span
                  className={styles.swatch}
                  style={{ background: row.colour ?? "transparent" }}
                  data-empty={row.colour === null ? "" : undefined}
                  aria-hidden="true"
                />
                {onOpenGroup && row.id !== null ? (
                  <button type="button" className={styles.open} onClick={() => onOpenGroup(row.id!)}>
                    {row.name}
                  </button>
                ) : (
                  row.name
                )}
              </span>
            ),
          },
          { id: "spent", header: mtd ? "So far" : "Spent", align: "right", cell: (row) => <Money {...row.spent} /> },
          {
            id: "usual",
            header: mtd ? "Usual by now" : "Usual",
            align: "right",
            cell: (row) =>
              row.usual ? <span className={styles.quiet}>{<Money {...row.usual} />}</span> : "",
          },
          {
            id: "change",
            header: "Change",
            align: "right",
            cell: (row) => (row.usual ? <SpendingChange spent={row.spent} usual={row.usual} /> : ""),
          },
        ]}
        total={{
          group: "Total",
          spent: <Money {...overview.spent} />,
          usual: overview.usual_period ? <Money {...overview.usual_period} /> : "",
          change: <SpendingChange spent={overview.spent} usual={overview.usual_period} />,
        }}
      />
    </Panel>
  );
}

function ComingUpPanel({ items, overview }: { items: RecurringItem[]; overview: Overview }) {
  const currency = overview.spent.currency;
  const signed = (item: RecurringItem): Amount => ({
    minor: item.direction === "in" ? item.amount.minor : -item.amount.minor,
    currency: item.amount.currency,
  });
  // Transfers between your own accounts are listed but not counted in the sums.
  const counted = items.filter((item) => item.counts_as !== "not_counted");
  const sumOf = (direction: "in" | "out") =>
    counted.filter((item) => item.direction === direction).reduce((sum, item) => sum + item.amount.minor, 0);
  const into = sumOf("in");
  const out = sumOf("out");
  const month = monthName(overview.today);
  return (
    <Panel
      title="Coming up"
      note={`rest of ${month}: ${signedMoney({ minor: into, currency })} in, ${signedMoney({ minor: -out, currency })} out`}
    >
      {items.length === 0 ? (
        <p className={styles.quiet}>Nothing more is expected this month.</p>
      ) : (
        <DataTable
          caption="Recurring items still to come this month"
          rows={items}
          rowKey={(item) => `${item.vendor}-${item.next_on}`}
          columns={[
            { id: "date", header: "Date", cell: (item) => (item.next_on ? formatShortDay(item.next_on) : "") },
            { id: "what", header: "What", rowHeader: true, cell: (item) => item.vendor },
            {
              id: "amount",
              header: "Amount",
              align: "right",
              cell: (item) => (
                <span className="figures">
                  {item.approximate && <span className={styles.quiet}>about </span>}
                  {signedMoney(signed(item))}
                </span>
              ),
            },
            {
              id: "often",
              header: "How often",
              cell: (item) => (
                <span className={styles.quiet}>
                  {RHYTHM_WORDS[item.rhythm]}
                  {item.counts_as === "not_counted" && ", not counted"}
                </span>
              ),
            },
          ]}
          total={{
            date: "Net",
            amount: <span className="figures">{signedMoney({ minor: into - out, currency })}</span>,
          }}
        />
      )}
    </Panel>
  );
}

function ByMonthPanel({ overview }: { overview: Overview }) {
  const byMonth = overview.by_month ?? [];
  const currency = overview.spent.currency;
  const labels = byMonth.map((entry, index) =>
    index === byMonth.length - 1 ? `${monthName(entry.month)} so far` : monthName(entry.month),
  );
  return (
    <Panel title="Spending by month" note="against a usual month">
      <ChartBox height={230} fallbackWidth={560} grow="row">
        {(size) => (
          <ColumnsAgainstUsual
            title="Spending by month"
            labels={labels}
            values={byMonth.map((entry) => entry.spent.minor)}
            usual={overview.usual_month?.minor ?? null}
            formatTick={(minor) => formatWholeUnits(Math.round(minor), currency)}
            formatValue={(minor) => formatMoney(Math.round(minor), currency)}
            {...size}
          />
        )}
      </ChartBox>
    </Panel>
  );
}

/** Where the focus goes once a save's new answer is in: the same transaction's control,
 * else the row that took its place, else the list itself (design Decision 3). */
interface Refocus {
  id: number;
  place: number;
  from: Overview;
}

/** The latest transactions, or only those to sort, each category changed in place (11.38, 11.39). */
function TransactionsPanel({
  overview,
  accounts,
  groups,
  onReach,
  onSave,
}: Pick<OverviewScreenProps, "overview" | "groups" | "onReach" | "onSave"> & {
  accounts: { id: number; name: string; mask: null }[];
}) {
  const [onlyToSort, setOnlyToSort] = useState(false);
  const [refocus, setRefocus] = useState<Refocus | null>(null);
  const list = useRef<HTMLDivElement>(null);
  const toSort = overview.to_sort_count;
  const only = onlyToSort && toSort > 0;
  const rows = only ? overview.latest_to_sort : overview.latest;

  useEffect(() => {
    if (!refocus || refocus.from === overview || !list.current) return;
    const box = list.current;
    const controls = [...box.querySelectorAll<HTMLButtonElement>('button[aria-haspopup="listbox"]')];
    const same = box.querySelector<HTMLButtonElement>(`[data-transaction="${refocus.id}"] button`);
    (same ?? controls[refocus.place] ?? box).focus();
    setRefocus(null);
  }, [overview, refocus]);

  const picking =
    onReach && onSave
      ? {
          groups,
          onReach,
          onSave: (transactionId: number, categoryId: number, everyTime: boolean) => {
            setRefocus({ id: transactionId, place: rows.findIndex((row) => row.id === transactionId), from: overview });
            onSave(transactionId, categoryId, everyTime);
          },
        }
      : undefined;

  const counted = `${overview.latest.length} most recent`;
  const note =
    toSort > 0 ? (
      <span className={styles.sortNote}>
        {`${counted}, ${toSort.toLocaleString("en-US")} to sort`}
        <Checkbox label="Only to sort" checked={onlyToSort} onChange={setOnlyToSort} />
      </span>
    ) : (
      counted
    );

  return (
    <Panel title="Transactions" note={note}>
      <div ref={list} tabIndex={-1} className={styles.transactions}>
        <TransactionsTable
          caption={only ? "The latest transactions still to sort" : "The latest transactions"}
          transactions={rows}
          accounts={accounts}
          markToSort
          picking={picking}
        />
      </div>
    </Panel>
  );
}

export function OverviewScreen({ overview, onOpenGroup, groups, onReach, onSave }: OverviewScreenProps) {
  const currency = overview.net_worth.currency;
  const accounts = [
    ...new Map(
      overview.latest.map((transaction) => [
        transaction.account_id,
        { id: transaction.account_id, name: transaction.account ?? "", mask: null },
      ]),
    ).values(),
  ];
  const mtd = overview.period === "MTD";
  return (
    <div className={styles.screen}>
      <FigureRow figures={figuresFor(overview)} />

      <div className={styles.wideLeft}>
        <Panel title="Net worth" note="at each month's end">
          <ChartBox height={260} fallbackWidth={760} grow="row">
            {(size) => (
              <TrendChart
                title="Net worth"
                seriesName="Net worth"
                points={overview.net_worth_by_month.map((month) => ({
                  label: monthWithYear(month.month),
                  value: month.net_worth.minor,
                }))}
                formatTick={(minor) => formatWholeUnits(Math.round(minor), currency)}
                formatValue={(minor) => formatMoney(Math.round(minor), currency)}
                {...size}
              />
            )}
          </ChartBox>
        </Panel>
        <GroupsPanel overview={overview} onOpenGroup={onOpenGroup} />
      </div>

      <div className={styles.wideRight}>
        {mtd ? <ComingUpPanel items={overview.coming_up ?? []} overview={overview} /> : <ByMonthPanel overview={overview} />}
        <TransactionsPanel overview={overview} accounts={accounts} groups={groups} onReach={onReach} onSave={onSave} />
      </div>
    </div>
  );
}
