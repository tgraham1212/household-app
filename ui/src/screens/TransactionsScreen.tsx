// Cash flow, Register (requirements 10.14, 11.21 and 11.22): the chosen
// account's transactions, or every account's together, newest first, a page at
// a time, and the day the history begins. Each row shows its category and how
// often it repeats. Given the owner's categories, the chosen transaction sits in
// a panel beside the list, where its category is changed.

import { type RefObject, useLayoutEffect, useRef } from "react";
import type { Account, CategoryGroup, RegisterColumn, RegisterNarrowing, Show, TransactionPage, VendorHistory } from "../api/client";
import { Button } from "../components/Button";
import { MenuCheck } from "../components/ColumnHeading";
import { Panel } from "../components/Panel";
import { SearchBox } from "../components/SearchBox";
import { Switch } from "../components/Switch";
import { formatDay } from "../format/dates";
import { TransactionPanel, VendorPanel } from "./TransactionPanel";
import layout from "./TransactionsScreen.module.css";
import styles from "./views.module.css";
import { accountTitle, TransactionsTable, type TransactionSorting } from "./views";

export const PAGE_SIZE = 100;

/** The Register with no search, no category filter, newest first (requirement 11.43). */
export const REGISTER_UNNARROWED: RegisterNarrowing = { q: "", categories: [], sort: "date", order: "desc" };

export interface TransactionsScreenProps {
  /** The accounts to choose from. */
  accounts: Account[];
  /** The chosen account's page of transactions, or all accounts', once it has arrived. */
  page: TransactionPage | null;
  onChoose: (accountId: number | null) => void;
  onPage: (page: number) => void;
  /** The owner's groups and categories. With them, and onReach and onSave, the panel is shown. */
  groups?: readonly CategoryGroup[];
  /** The transaction shown in the panel; with none, or one not on this page, the newest. */
  chosenId?: number | null;
  /** Called with a transaction's id when its row is chosen. */
  onChooseRow?: (transactionId: number) => void;
  /** How many other transactions an "every time" rule would change. */
  onReach?: (transactionId: number, categoryId: number) => Promise<number>;
  /** Save a transaction's category, once or every time for its vendor. */
  onSave?: (transactionId: number, categoryId: number | null, everyTime: boolean) => void;
  /** The chosen transaction's vendor and its history. With onShowVendor, the vendor panel is shown. */
  onVendor?: (transactionId: number) => Promise<VendorHistory>;
  /** List only the vendor's transactions, given its key. */
  onShowVendor?: (vendor: { key: string; direction: "in" | "out" }) => void;
  /** The search, category filter and sort now (requirements 11.40 to 11.43). */
  narrow?: RegisterNarrowing;
  /** Search, filter or sort the list; the list goes back to its first page. */
  onNarrow?: (narrow: RegisterNarrowing) => void;
}

const FILTERS: Show[] = ["all", "to_sort", "recurring", "one_time"];

/** The Register's filters, for the views row (requirement 11.21). */
export function RegisterFilters({
  show,
  toSort,
  onShow,
}: {
  show: Show;
  /** How many transactions are to sort, whatever the filter. */
  toSort: number;
  onShow: (show: Show) => void;
}) {
  const words: Record<Show, string> = {
    all: "All",
    to_sort: `To sort (${toSort.toLocaleString("en-US")})`,
    recurring: "Recurring",
    one_time: "One-time",
  };
  return (
    <Switch label="Show" options={FILTERS.map((id) => ({ id, label: words[id] }))} value={show} onChange={onShow} />
  );
}

const NONE: Record<Show, string> = {
  all: "No transactions yet.",
  to_sort: "Nothing to sort.",
  recurring: "No recurring transactions.",
  one_time: "No one-time transactions.",
};

const ALL = "all";

/** A heading sorts by its column, or turns its order around when it is the one in use. */
function sortedBy(narrow: RegisterNarrowing, column: RegisterColumn): RegisterNarrowing {
  if (narrow.sort === column) return { ...narrow, order: narrow.order === "asc" ? "desc" : "asc" };
  return { ...narrow, sort: column, order: column === "date" ? "desc" : "asc" };
}

/** The Category heading's menu: sort by group, then a checklist of groups and their categories. */
function CategoryMenu({
  groups,
  narrow,
  onNarrow,
}: {
  groups: readonly CategoryGroup[];
  narrow: RegisterNarrowing;
  onNarrow: (narrow: RegisterNarrowing) => void;
}) {
  const ticked = new Set(narrow.categories);
  const offered = groups.filter((group) => group.counts_as !== "not_counted" && group.categories.length > 0);
  const byGroup = narrow.sort === "category";
  const setCategories = (ids: Set<number>) => onNarrow({ ...narrow, categories: Array.from(ids) });
  return (
    <>
      <MenuCheck
        label="Sort by group, then category"
        checked={byGroup}
        onChange={(checked) =>
          onNarrow(checked ? { ...narrow, sort: "category", order: "asc" } : { ...narrow, sort: "date", order: "desc" })
        }
      />
      <div className={layout.choices}>
        {offered.map((group) => {
          const count = group.categories.filter((category) => ticked.has(category.id)).length;
          const all = count === group.categories.length;
          return (
            <div key={group.id} className={layout.group}>
              <MenuCheck
                label={group.name}
                checked={all}
                mixed={count > 0 && !all}
                onChange={(checked) => {
                  const next = new Set(ticked);
                  for (const category of group.categories) {
                    if (checked) next.add(category.id);
                    else next.delete(category.id);
                  }
                  setCategories(next);
                }}
              />
              {group.categories.map((category) => (
                <MenuCheck
                  key={category.id}
                  label={category.name}
                  indent
                  checked={ticked.has(category.id)}
                  onChange={(checked) => {
                    const next = new Set(ticked);
                    if (checked) next.add(category.id);
                    else next.delete(category.id);
                    setCategories(next);
                  }}
                />
              ))}
            </div>
          );
        })}
      </div>
      <div className={layout.menuFoot}>
        <span className={styles.quiet}>
          {ticked.size === 0 ? "Every category" : `${ticked.size} ${ticked.size === 1 ? "category" : "categories"}`}
        </span>
        <Button compact onClick={() => onNarrow({ ...narrow, categories: [] })}>
          Clear
        </Button>
      </div>
    </>
  );
}

/** The vendor the list is narrowed to, for the views row, with a way to clear it (requirement 11.36). */
export function RegisterVendor({ vendor, onClear }: { vendor: string; onClear: () => void }) {
  return (
    <span className={layout.vendor}>
      <span>{vendor}</span>
      <Button compact onClick={onClear}>
        Clear
      </Button>
    </span>
  );
}

/**
 * The account picker, for the right of the views row. A null account is all of them. Only
 * accounts holding a transaction are offered, whatever the filter, with the chosen account
 * kept even when it holds none (requirement 11.37).
 */
export function AccountPicker({
  accounts,
  chosenId,
  onChoose,
}: {
  accounts: Account[];
  chosenId: number | null;
  onChoose: (accountId: number | null) => void;
}) {
  return (
    <select
      aria-label="Account"
      className={`${styles.select} ${styles.picker}`}
      value={chosenId ?? ALL}
      onChange={(event) => onChoose(event.target.value === ALL ? null : Number(event.target.value))}
    >
      <option value={ALL}>All accounts</option>
      {accounts
        .filter((account) => account.transactions > 0 || account.id === chosenId)
        .map((account) => (
          <option key={account.id} value={account.id}>
            {account.name}, {account.institution ?? "no institution"} {account.mask ? `…${account.mask}` : ""}
          </option>
        ))}
    </select>
  );
}

export function TransactionsScreen({
  accounts,
  page,
  onPage,
  groups,
  chosenId,
  onChooseRow,
  onReach,
  onSave,
  onVendor,
  onShowVendor,
  narrow = REGISTER_UNNARROWED,
  onNarrow,
}: TransactionsScreenProps) {
  const panes = useRef<HTMLDivElement>(null);
  const sideBySide = accounts.length > 0 && page !== null && groups !== undefined && onReach !== undefined && onSave !== undefined;
  useToWindowFoot(panes, sideBySide);
  if (accounts.length === 0) {
    return (
      <Panel title="Register">
        <p>No accounts yet.</p>
      </Panel>
    );
  }
  if (page === null) return null;
  const { account, transactions, total } = page;
  const first = (page.page - 1) * PAGE_SIZE + 1;
  const last = first + transactions.length - 1;
  const note = [account?.institution, page.history_begins_on && `History begins ${formatDay(page.history_begins_on)}`]
    .filter(Boolean)
    .join(". ");
  const withPanel = groups !== undefined && onReach !== undefined && onSave !== undefined;
  const chosen = withPanel
    ? (transactions.find((transaction) => transaction.id === chosenId) ?? transactions[0] ?? null)
    : null;
  const named = new Map(accounts.map((entry) => [entry.id, entry.name]));
  const isSet = narrow.q !== "" || narrow.categories.length > 0 || narrow.sort !== "date" || narrow.order !== "desc";
  const sorting: TransactionSorting | undefined = onNarrow && {
    column: narrow.sort,
    order: narrow.order,
    onSort: (column) => onNarrow(sortedBy(narrow, column)),
    categoryMenu: groups && (() => <CategoryMenu groups={groups} narrow={narrow} onNarrow={onNarrow} />),
    categoryFiltered: narrow.categories.length > 0,
  };
  const list = (
    <Panel
      title={account ? accountTitle(account) : "All accounts"}
      beside={
        isSet &&
        onNarrow && (
          <>
            <span className={styles.quiet}>
              {total.toLocaleString("en-US")} of {page.of.toLocaleString("en-US")}
            </span>
            <Button kind="link" compact onClick={() => onNarrow(REGISTER_UNNARROWED)}>
              Clear all
            </Button>
          </>
        )
      }
      note={
        onNarrow ? (
          <span className={layout.tools}>
            {note}
            <span className={layout.search}>
              <SearchBox
                label="Search transactions"
                placeholder="Search descriptions and amounts"
                value={narrow.q}
                onSearch={(q) => onNarrow({ ...narrow, q })}
              />
            </span>
          </span>
        ) : (
          note
        )
      }
    >
      {total === 0 ? (
        <p>{isSet ? "No transactions match." : NONE[page.show]}</p>
      ) : (
        <>
          <TransactionsTable
            caption={account ? `Transactions of ${account.name}` : "Transactions of all accounts"}
            transactions={transactions}
            accounts={account ? undefined : accounts}
            repeats
            markToSort
            sorting={sorting}
            chosenId={chosen?.id}
            onChoose={withPanel ? onChooseRow : undefined}
          />
          <div className={styles.pager}>
            <span className={styles.quiet}>
              {first.toLocaleString("en-US")} to {last.toLocaleString("en-US")} of {total.toLocaleString("en-US")}
            </span>
            <span className={styles.pagerButtons}>
              <Button kind="link" disabled={page.page <= 1} onClick={() => onPage(page.page - 1)}>
                Newer
              </Button>
              <Button kind="link" disabled={page.page >= page.pages} onClick={() => onPage(page.page + 1)}>
                Older
              </Button>
            </span>
          </div>
        </>
      )}
    </Panel>
  );
  if (!withPanel) return list;
  return (
    <div className={layout.register} ref={panes}>
      {list}
      {chosen && (
        <div className={layout.side}>
          <TransactionPanel
            transaction={chosen}
            groups={groups}
            account={chosen.account ?? named.get(chosen.account_id) ?? null}
            onReach={onReach}
            onSave={onSave}
          />
          {onVendor && onShowVendor && (
            <VendorPanel
              transactionId={chosen.id}
              category={chosen.category?.name ?? null}
              onVendor={onVendor}
              onShowVendor={onShowVendor}
            />
          )}
        </div>
      )}
    </div>
  );
}

/** The space kept under the two columns, as under the rest of the page. */
const FOOT_GAP = 24;
/** The columns are never shorter than this, however short the window. */
const SHORTEST = 320;
/** The width at which the two columns stack and the page scrolls as one. */
const STACKED = "(max-width: 820px)";

/**
 * The list and the column beside it end at the window's foot and scroll each on its own,
 * so the chosen transaction and its vendor stay in view beside a long list, and no empty
 * strip runs down beside it (requirement 7.22). When the columns stack, the page scrolls.
 */
function useToWindowFoot(ref: RefObject<HTMLDivElement | null>, active: boolean) {
  useLayoutEffect(() => {
    const box = ref.current;
    if (!active || !box) return;
    const fit = () => {
      if (typeof window.matchMedia === "function" && window.matchMedia(STACKED).matches) {
        box.style.height = "";
        return;
      }
      const top = box.getBoundingClientRect().top + window.scrollY;
      box.style.height = `${Math.max(SHORTEST, window.innerHeight - top - FOOT_GAP)}px`;
    };
    fit();
    window.addEventListener("resize", fit);
    const observer = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(fit);
    observer?.observe(document.body);
    return () => {
      window.removeEventListener("resize", fit);
      observer?.disconnect();
      box.style.height = "";
    };
  }, [ref, active]);
}
