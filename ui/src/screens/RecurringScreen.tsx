// Cash flow, Recurring (requirement 11.20): the recurring money in and out a
// month, the vendors that wait for the owner's word while any do, and the
// recurring items grouped by how often they come. Each item shows its vendor,
// group and category, account, usual amount, last and next dates, and what it
// comes to over a year.

import type { Amount, Recurring, RecurringItem } from "../api/client";
import { Button } from "../components/Button";
import { DataTable } from "../components/DataTable";
import { FigureRow } from "../components/FigureRow";
import { Money } from "../components/Money";
import { Panel } from "../components/Panel";
import { formatDay, formatShortDay } from "../format/dates";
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

/** A date; yearly and three-monthly items show the year too. */
function when(item: RecurringItem, iso: string | null): string {
  if (iso === null) return "";
  return item.rhythm === "yearly" || item.rhythm === "every_three_months" ? formatDay(iso) : formatShortDay(iso);
}

const vendorKey = (item: RecurringItem) => `${item.vendor} ${item.direction}`;

export function RecurringScreen({ recurring, onMark }: RecurringScreenProps) {
  const { in_a_month: moneyIn, out_a_month: moneyOut, groups, to_sort: toSort } = recurring;
  const items = groups.reduce((count, group) => count + group.items.length, 0);
  const left = { minor: moneyIn.minor - moneyOut.minor, currency: moneyIn.currency };

  return (
    <div className={styles.screen}>
      <div className={styles.figures}>
        <FigureRow
          figures={[
            { label: "Recurring in, a month", value: <Signed amount={moneyIn} direction="in" /> },
            { label: "Recurring out, a month", value: <Signed amount={moneyOut} direction="out" /> },
            { label: "Left for everything else", value: <Money minor={left.minor} currency={left.currency} /> },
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
        {groups.length === 0 ? (
          <p className={styles.quiet}>Nothing recurs yet.</p>
        ) : (
          groups.map((group, index) => (
            <div key={group.rhythm} className={`${styles.rhythm} ${styles.wide}`}>
              <h3 className={styles.rhythmName}>{sentence(RHYTHM_WORDS[group.rhythm])}</h3>
              <DataTable
                caption={`Recurring ${RHYTHM_WORDS[group.rhythm]}`}
                rows={group.items}
                rowKey={vendorKey}
                showHeadings={index === 0}
                columns={[
                  { id: "vendor", header: "Vendor", rowHeader: true, cell: (item) => item.vendor },
                  { id: "group", header: "Group", cell: (item) => item.category?.group ?? <NotGiven text="to sort" /> },
                  { id: "category", header: "Category", cell: (item) => item.category?.name ?? "" },
                  { id: "account", header: "Account", cell: (item) => item.account ?? <NotGiven /> },
                  { id: "amount", header: "Usual amount", align: "right", cell: (item) => <UsualAmount item={item} /> },
                  { id: "last", header: "Last", cell: (item) => when(item, item.last_on) },
                  { id: "next", header: "Next", cell: (item) => when(item, item.next_on) },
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
    </div>
  );
}
