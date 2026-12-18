// Cash flow, Recurring (requirements 11.20, 11.32 to 11.34): the recurring money in and out
// a month, what is left and what is due in the next 30 days, the vendors that wait for the
// owner's word while any do, the recurring items grouped by how often they come (each with a
// dot on every day it is due over 12 months), and the bills ahead month by month.

import type { Amount, Recurring, RecurringItem } from "../api/client";
import { ChartBox } from "../charts/ChartBox";
import { StackedColumns } from "../charts/StackedColumns";
import { Button } from "../components/Button";
import { DataTable } from "../components/DataTable";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatShortDay } from "../format/dates";
import { moneyFormats, monthShort } from "./cashFlowParts";
import { MonthAxis, RecurringDots } from "./RecurringDots";
import styles from "./RecurringScreen.module.css";
import { NotGiven, RHYTHM_WORDS } from "./views";

/** "every week" as "Every week". */
const sentence = (words: string) => words.charAt(0).toUpperCase() + words.slice(1);

/** How often, as the tables are headed. */
export type Mark = "recurring" | "one_time";

export interface RecurringScreenProps {
  recurring: Recurring;
  /** The owner marks a vendor to sort as Recurring or One-time. */
  onMark: (vendor: string, decision: Mark) => void;
}

/** An amount with its direction: money in as "+", money out as "−". */
function Signed({ amount, direction }: { amount: Amount; direction: "in" | "out" }) {
  return direction === "in" ? (
    <span className="figures">+<Money minor={amount.minor} currency={amount.currency} /></span>
  ) : (
    <Money minor={-amount.minor} currency={amount.currency} />
  );
}

function UsualAmount({ item }: { item: RecurringItem }) {
  return (
    <>
      {item.approximate && <span className={styles.quiet}>about </span>}
      <Signed amount={item.amount} direction={item.direction} />
    </>
  );
}

const plural = (count: number, noun: string) => `${count} ${noun}${count === 1 ? "" : "s"}`;

const vendorKey = (item: RecurringItem) => `${item.vendor} ${item.direction}`;

export function RecurringScreen({ recurring, onMark }: RecurringScreenProps) {
  const { in_a_month: moneyIn, out_a_month: moneyOut, groups, to_sort: toSort, due_soon: dueSoon, months_ahead: ahead } = recurring;
  const items = groups.reduce((count, group) => count + group.items.length, 0);
  const left = { minor: moneyIn.minor - moneyOut.minor, currency: moneyIn.currency };
  const months = ahead.map((entry) => entry.month);
  // The dots of every row are sized against the largest amount in the view.
  const largest = Math.max(0, ...groups.flatMap((group) => group.items.map((item) => item.amount.minor)));

  return (
    <div className={styles.screen}>
      <div className={styles.figures}>
        <FigureRow
          figures={[
            { label: "Recurring in, a month", value: <Signed amount={moneyIn} direction="in" /> },
            {
              label: "Recurring out, a month",
              value: <Signed amount={moneyOut} direction="out" />,
              note: plural(recurring.bills, "bill"),
            },
            { label: "Left for everything else", value: <Money minor={left.minor} currency={left.currency} /> },
            {
              label: "Due in the next 30 days",
              value: <Money minor={-dueSoon.amount.minor} currency={dueSoon.amount.currency} />,
              note: `${plural(dueSoon.count, "bill")}, to ${formatShortDay(dueSoon.through)}`,
            },
          ]}
        />
      </div>

      {toSort.length > 0 && (
        <Panel title={`To sort (${toSort.length})`}>
          <div className={styles.wide}>
            <DataTable
              caption="Vendors to sort as recurring or one-time"
              rows={toSort}
              rowKey={vendorKey}
              columns={[
                { id: "vendor", header: "Vendor", rowHeader: true, cell: (item) => item.vendor },
                {
                  id: "often",
                  header: "How often",
                  cell: (item) => `About ${RHYTHM_WORDS[item.rhythm]}`,
                },
                { id: "category", header: "Category", cell: (item) => item.category?.name ?? <NotGiven text="to sort" /> },
                { id: "amount", header: "Usual amount", align: "right", cell: (item) => <UsualAmount item={item} /> },
                { id: "seen", header: "Seen", align: "right", cell: (item) => `${item.visits} times` },
                {
                  id: "mark",
                  header: "Mark as",
                  align: "right",
                  cell: (item) => (
                    <span className={styles.buttons}>
                      <Button compact onClick={() => onMark(item.vendor, "recurring")}>
                        Recurring
                      </Button>
                      <Button compact onClick={() => onMark(item.vendor, "one_time")}>
                        One-time
                      </Button>
                    </span>
                  ),
                },
              ]}
            />
          </div>
        </Panel>
      )}

      <Panel title="Recurring" note={items === 1 ? "1 item" : `${items} items`}>
        <ul className={styles.key} aria-label="Dots">
          <li data-kind="in">
            <svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4.5" /></svg>
            Money in
          </li>
          <li data-kind="bill">
            <svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4.5" /></svg>
            A bill
          </li>
          <li data-kind="transfer">
            <svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4.5" /></svg>
            A transfer, not counted
          </li>
        </ul>
        {groups.length === 0 ? (
          <p className={styles.quiet}>Nothing recurs yet.</p>
        ) : (
          groups.map((group) => (
            <div key={group.rhythm} className={`${styles.rhythm} ${styles.wide}`}>
              <h3 className={styles.rhythmName}>{sentence(RHYTHM_WORDS[group.rhythm])}</h3>
              <DataTable
                caption={`Recurring ${RHYTHM_WORDS[group.rhythm]}`}
                rows={group.items}
                rowKey={vendorKey}
                columns={[
                  { id: "vendor", header: "Vendor", rowHeader: true, cell: (item) => item.vendor },
                  { id: "category", header: "Category", cell: (item) => item.category?.name ?? <NotGiven text="to sort" /> },
                  { id: "amount", header: "Usual", align: "right", cell: (item) => <UsualAmount item={item} /> },
                  {
                    id: "dots",
                    header: (
                      <>
                        <MonthAxis months={months} />
                        <span className="visually-hidden">Due days</span>
                      </>
                    ),
                    cell: (item) => <RecurringDots item={item} months={months} largest={largest} />,
                  },
                  {
                    id: "year",
                    header: "A year",
                    align: "right",
                    cell: (item) =>
                      item.a_year ? (
                        <Signed amount={item.a_year} direction={item.direction} />
                      ) : (
                        <span className={styles.quiet}>not counted</span>
                      ),
                  },
                ]}
              />
            </div>
          ))
        )}
      </Panel>

      {ahead.length > 0 && (
        <Panel title="Bills ahead by month">
          <ChartBox height={190} fallbackWidth={1040} grow="window">
            {(size) => (
              <StackedColumns
                title="Bills ahead by month"
                labels={months.map(monthShort)}
                series={[{ name: "Bills", color: "loss", values: ahead.map((entry) => entry.bills.minor) }]}
                {...size}
                {...moneyFormats(moneyOut.currency)}
              />
            )}
          </ChartBox>
        </Panel>
      )}
    </div>
  );
}
