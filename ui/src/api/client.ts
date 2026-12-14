// The one place the screen talks to the engine (requirement 5.5).
// Every other screen file gets its data by calling the functions here.
// Paths are relative, so the screen works wherever the engine serves it:
// a browser tab or the app's own window.
//
// The requests are listed in docs/local-api.md. Passwords and recovery keys
// are sent in the body of a request and kept nowhere by this file.

/** What the newest backup came to at this sign-in: one or the other is set. */
export interface BackupStatus {
  /** When the newest backup copy was made (UTC, ISO 8601). */
  newest: string | null;
  /** Why this sign-in made no copy. */
  missed: string | null;
}

export interface Status {
  app: string;
  version: string;
  /** The profile that is open, if one is. */
  profile: string | null;
  /** The profile that was locked, which the screen offers to unlock. */
  locked: string | null;
  /** A new profile's recovery key is waiting to be confirmed as saved. */
  recovery_key_waiting: boolean;
  backup: BackupStatus | null;
}

export interface ProfileList {
  profiles: string[];
  last_used: string | null;
  /** The demo profile's password is published; the sign-in screen states it. */
  demo: { name: string; password: string };
}

export interface CreatedProfile {
  name: string;
  /** Shown once. The engine returns it at no other time. */
  recovery_key: string;
}

/** The engine answered, and the answer was no. */
export class Refusal extends Error {
  /** The HTTP status code, as listed in docs/local-api.md. */
  readonly code: number;
  /** Seconds before another password will be looked at, when a wait is set. */
  readonly waitSeconds: number | null;

  constructor(code: number, message: string, waitSeconds: number | null = null) {
    super(message);
    this.name = "Refusal";
    this.code = code;
    this.waitSeconds = waitSeconds;
  }
}

const TIMEOUT_MS = 5000;
// Setting a password runs Argon2id twice and may write a safety copy first.
const SLOW_TIMEOUT_MS = 30000;

async function request<T>(path: string, init?: RequestInit, timeout = TIMEOUT_MS): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(`/api/${path}`, {
      ...init,
      signal: controller.signal,
      headers: { "Content-Type": "application/json" },
    });
    if (response.status === 204) return undefined as T;
    const body = await response.json();
    if (!response.ok) {
      const wait = typeof body.wait_seconds === "number" ? body.wait_seconds : null;
      throw new Refusal(response.status, body.detail ?? `Request failed (${response.status})`, wait);
    }
    return body as T;
  } finally {
    clearTimeout(timer);
  }
}

function send<T>(method: string, path: string, body?: object, timeout?: number): Promise<T> {
  const init: RequestInit = { method };
  if (body !== undefined) init.body = JSON.stringify(body);
  return request<T>(path, init, timeout);
}

export function getStatus(): Promise<Status> {
  return request<Status>("status");
}

export function listProfiles(): Promise<ProfileList> {
  return request<ProfileList>("profiles");
}

/** Create a profile and open it. The answer carries its recovery key, once. */
export function createProfile(name: string, password: string): Promise<CreatedProfile> {
  return send<CreatedProfile>("POST", "profiles", { name, password }, SLOW_TIMEOUT_MS);
}

/** Sign in, or unlock: open the named profile with its password. */
export function signIn(name: string, password: string): Promise<Status> {
  return send<Status>("PUT", "profiles/open", { name, password }, SLOW_TIMEOUT_MS);
}

/** Lock: the engine closes the open profile. */
export function lock(): Promise<Status> {
  return send<Status>("DELETE", "profiles/open");
}

/** Ask the engine to put the waiting recovery key on the clipboard. No text is sent. */
export function copyRecoveryKey(): Promise<void> {
  return send<void>("POST", "profiles/open/recovery-key/copy");
}

/** The key has been saved; the engine forgets it. */
export function forgetRecoveryKey(): Promise<void> {
  return send<void>("DELETE", "profiles/open/recovery-key");
}

export type WayIn = { recoveryKey: string } | { windowsAccount: true };

/** Set a new password, given the recovery key or this PC's Windows account. */
export function setNewPassword(name: string, newPassword: string, wayIn: WayIn): Promise<Status> {
  const body =
    "recoveryKey" in wayIn
      ? { new_password: newPassword, recovery_key: wayIn.recoveryKey }
      : { new_password: newPassword, windows_account: true };
  return send<Status>("POST", `profiles/${encodeURIComponent(name)}/password`, body, SLOW_TIMEOUT_MS);
}

// -- accounts, and what is in them (docs/connected-accounts.md) ---------------

/** An amount in whole minor units (cents for US dollars) with its currency. */
export interface Amount {
  minor: number;
  currency: string;
}

export const ACCOUNT_KINDS = ["checking", "savings", "credit_card", "investment", "loan", "other"] as const;
export type AccountKind = (typeof ACCOUNT_KINDS)[number];

export interface AccountName {
  id: number;
  name: string;
  kind: AccountKind;
  /** The owner chose the kind, so a refresh leaves it alone. */
  kind_set_by_owner: boolean;
  institution: string | null;
  /** The last digits of the account number, as the institution shows them. */
  mask: string | null;
  /** What the institution calls this kind of account. */
  reported: string | null;
}

/** An account with its latest balance. A figure the institution did not give is null. */
export interface Account extends AccountName {
  balance: Amount | null;
  available: Amount | null;
  limit: Amount | null;
  /** The day the balance was read (ISO date), or null when none has been. */
  balance_on: string | null;
}

/** One of the owner's categories, with its group and what that counts as. */
export interface CategoryRef {
  id: number;
  name: string;
  group_id: number;
  group: string;
  counts_as: "spending" | "income" | "not_counted";
}

export type Rhythm = "weekly" | "every_two_weeks" | "twice_monthly" | "monthly" | "every_three_months" | "yearly";

export interface Transaction {
  id: number;
  /** The account it belongs to, one of those `listAccounts` gives. */
  account_id: number;
  /** The account's name. */
  account?: string | null;
  posted_on: string;
  description: string;
  merchant: string | null;
  /** The vendor: the merchant name, or the description without store numbers (Calc 4). */
  vendor: string;
  /** The bank's detailed label, or its primary one. */
  bank_label: string | null;
  /** The owner's category, or null while it is "To sort" (Calc 5). */
  category: CategoryRef | null;
  /** Where the category came from: the owner, a vendor rule, the bank's label, or none. */
  category_from: "you" | "rule" | "bank" | "none";
  /** How often it repeats, when it belongs to a recurring item. */
  repeats: Rhythm | null;
  pending: boolean;
  amount: Amount | null;
}

/** Which transactions a page holds (requirement 11.21). */
export type Show = "all" | "to_sort" | "recurring" | "one_time";

export interface TransactionPage {
  /** The chosen account, or null when the page holds every account's transactions. */
  account: AccountName | null;
  /** Newest first. */
  transactions: Transaction[];
  /** How many there are with this filter. */
  total: number;
  /** How many are "To sort", whatever the filter. */
  to_sort: number;
  show: Show;
  page: number;
  pages: number;
  /** The date of the oldest transaction held, or null when there are none. */
  history_begins_on: string | null;
}

export interface Position {
  name: string;
  symbol: string | null;
  /** Exact decimal text, as the institution gave it. */
  quantity: string;
  price: string | null;
  price_on: string | null;
  currency: string | null;
  value: Amount | null;
  cost_basis: Amount | null;
}

export interface HoldingsAccount extends AccountName {
  /** The day of the account's latest read. */
  as_of: string | null;
  /** The sum of the positions' values, when they share one currency. */
  total: Amount | null;
  /** Largest first. */
  positions: Position[];
}

export function listAccounts(): Promise<Account[]> {
  return request<{ accounts: Account[] }>("accounts").then((body) => body.accounts);
}

/** Set an account's kind. With null, it follows what its institution reports again. */
export function setAccountKind(accountId: number, kind: AccountKind | null): Promise<void> {
  return send<void>("PUT", `accounts/${accountId}/kind`, { kind });
}

/** One account's transactions, or with null every account's together, narrowed by `show`. */
export function listTransactions(accountId: number | null, page = 1, show: Show = "all"): Promise<TransactionPage> {
  const path = accountId === null ? "transactions" : `accounts/${accountId}/transactions`;
  return request<TransactionPage>(show === "all" ? `${path}?page=${page}` : `${path}?page=${page}&show=${show}`);
}

export function listHoldings(): Promise<HoldingsAccount[]> {
  return request<{ accounts: HoldingsAccount[] }>("holdings").then((body) => body.accounts);
}

// -- connections --------------------------------------------------------------

export interface Connection {
  id: number;
  institution: string;
  /** When it was last read in full (UTC, ISO 8601), or null when never. */
  refreshed_at: string | null;
  /** When a read was last tried. */
  tried_at: string | null;
  permission_ends_on: string | null;
  /** This PC holds the login. A profile opened on another PC may not. */
  connected_here: boolean;
  /** What the owner should know, in plain words. Empty when all is well. */
  attention: string[];
}

export interface RefreshResult {
  at?: string;
  /** The profile was changed and saved. */
  stored: boolean;
  connections: { institution: string; ok: boolean; message: string; notes: string[] }[];
  message: string;
  /** What was read from Tiingo, and what was not. */
  prices?: string;
}

export type RefreshState =
  | { state: "idle" }
  | { state: "running"; institution: string | null }
  | { state: "finished"; result: RefreshResult };

export type LinkingState =
  | { state: "idle" }
  | { state: "waiting"; what: string }
  | { state: "finished"; ok: boolean; message: string };

export interface Connections {
  connections: Connection[];
  /** Logins held on this PC that this profile does not have yet. */
  waiting: number;
  logins_used: number;
  login_limit: number;
  /** False for the demo profile, which connects to nothing. */
  can_connect: boolean;
  refresh: RefreshState;
  linking: LinkingState;
}

export interface TakenOver extends Connections {
  /** The institutions added to the profile. */
  taken: string[];
  /** Why each login that was not added was refused. */
  refused: string[];
}

export function listConnections(): Promise<Connections> {
  return request<Connections>("connections");
}

/** Add the logins already held on this PC to the open profile. Each is checked at Plaid. */
export function takeOverConnections(): Promise<TakenOver> {
  return send<TakenOver>("POST", "connections/take-over", undefined, SLOW_TIMEOUT_MS);
}

/** Start connecting an institution: Plaid's page opens in the browser. */
export function connectInstitution(): Promise<Connections> {
  return send<Connections>("POST", "connections", undefined, SLOW_TIMEOUT_MS);
}

/** Start renewing a connection's permission: Plaid's page opens in the browser. */
export function renewConnection(connectionId: number): Promise<Connections> {
  return send<Connections>("POST", `connections/${connectionId}/renewal`, undefined, SLOW_TIMEOUT_MS);
}

/** Start a refresh. It runs in the engine; `listConnections` tells how it is going. */
export function refreshConnections(): Promise<Connections> {
  return send<Connections>("POST", "connections/refresh");
}

// -- cash flow (docs/cash-flow.md) ---------------------------------------------

export type CountsAs = CategoryRef["counts_as"];
export type PeriodId = "MTD" | "3M" | "6M" | "YTD" | "1Y";

/** Amounts by month, oldest first, with their sum. */
export interface MonthsRow {
  months: Amount[];
  total: Amount;
}

/** A recurring item (Calc 6): a vendor that comes back on a regular rhythm. */
export interface RecurringItem {
  vendor: string;
  direction: "in" | "out";
  rhythm: Rhythm;
  category: CategoryRef | null;
  counts_as: CountsAs;
  account: string | null;
  /** The usual amount: the median of its visits. */
  amount: Amount;
  /** The amounts vary, so the amount is shown as "about". */
  approximate: boolean;
  low: Amount;
  high: Amount;
  last_on: string;
  /** Null when the next date cannot be told. */
  next_on: string | null;
  visits: number;
  /** The usual amount times the visits a year, or null when it is not counted. */
  a_year: Amount | null;
  /** The owner marked this vendor recurring. */
  decided_by_owner: boolean;
}

export interface Overview {
  period: PeriodId;
  starts_on: string;
  today: string;
  net_worth: Amount;
  /** Accounts left out of net worth because their balance is not known. */
  net_worth_left_out: string[];
  net_worth_change: Amount;
  net_worth_by_month: { month: string; net_worth: Amount }[];
  spent: Amount;
  income: Amount;
  saved: Amount;
  /** The usual amounts are null until there is a whole month of history. */
  usual_month: Amount | null;
  /** A usual month's spending, scaled to the period. */
  usual_period: Amount | null;
  spent_against_usual: Amount | null;
  /** How many whole months the usual month rests on. */
  usual_rests_on: number;
  groups: { id: number; name: string; spent: Amount; usual: Amount | null }[];
  to_sort_spent: Amount;
  latest: Transaction[];
  /** For the month to date only. */
  coming_up?: RecurringItem[];
  still_to_come?: Amount;
  income_to_come?: Amount;
  left_at_month_end?: Amount;
  /** For the longer periods only. */
  by_month?: { month: string; spent: Amount }[];
}

export interface YearGridCategory extends MonthsRow {
  id: number;
  name: string;
  /** Null until there is a whole month of history. */
  usual: Amount | null;
}

export interface YearGrid {
  /** The 12 months shown, oldest first, as YYYY-MM. */
  months: string[];
  /** The month still under way. */
  so_far: string;
  groups: (YearGridCategory & { categories: YearGridCategory[] })[];
  to_sort: MonthsRow;
  total: MonthsRow;
  usual_rests_on: number;
}

export interface CalendarMonth {
  month: string;
  today: string;
  days: { on: string; spent: Amount }[];
  total: Amount;
  before: string | null;
  after: string | null;
  history_begins_on: string | null;
}

export interface ByCategory {
  name: string;
  group_id: number;
  /** Null when a whole group is shown. */
  category_id: number | null;
  counts_as: CountsAs;
  months: string[];
  spent: MonthsRow;
  /** Null until there is a whole month of history. */
  usual: Amount | null;
  usual_rests_on: number;
  /** A group's categories; empty for a single category. */
  categories: { id: number; name: string; months: Amount[]; total: Amount }[];
  transactions: Transaction[];
}

export interface Income {
  months: string[];
  sources: ({ source: string } & MonthsRow)[];
  total: MonthsRow;
  /** Null when nothing has come in. */
  latest_month: string | null;
  deposits: Transaction[];
}

export interface Recurring {
  in_a_month: Amount;
  out_a_month: Amount;
  groups: { rhythm: Rhythm; items: RecurringItem[] }[];
  /** Vendors that look recurring and wait for the owner's word. */
  to_sort: RecurringItem[];
}

export interface CategoryGroup {
  id: number;
  name: string;
  counts_as: CountsAs;
  categories: { id: number; name: string }[];
}

export interface VendorRule {
  id: number;
  vendor: string;
  category: CategoryRef | null;
  transactions: number;
  set_on: string;
}

export interface BankLabel {
  label: string;
  /** The category the label goes to, or null for To sort. */
  category: CategoryRef | null;
  /** Matched at this exact label, rather than through its main label. */
  own_match: boolean;
  transactions: number;
}

export interface Categories {
  groups: CategoryGroup[];
  vendor_rules: VendorRule[];
  bank_labels: BankLabel[];
}

export function getOverview(period: PeriodId): Promise<Overview> {
  return request<Overview>(`overview?period=${period.toLowerCase()}`);
}

export function getYearGrid(): Promise<YearGrid> {
  return request<YearGrid>("cash-flow/year-grid");
}

/** A month's spending by day; with no month, the month of today. */
export function getCalendar(month?: string): Promise<CalendarMonth> {
  return request<CalendarMonth>(month ? `cash-flow/calendar?month=${month}` : "cash-flow/calendar");
}

export function getByCategory(choice: { kind: "group" | "category"; id: number }): Promise<ByCategory> {
  return request<ByCategory>(`cash-flow/by-category?${choice.kind}=${choice.id}`);
}

export function getIncome(): Promise<Income> {
  return request<Income>("cash-flow/income");
}

export function getRecurring(): Promise<Recurring> {
  return request<Recurring>("cash-flow/recurring");
}

/** Mark a vendor recurring or one-time; with null, forget the mark. */
export function markVendor(vendor: string, decision: "recurring" | "one_time" | null): Promise<void> {
  return send<void>("PUT", "recurring/vendors", { vendor, decision });
}

export function getCategories(): Promise<Categories> {
  return request<Categories>("categories");
}

/** How many other transactions an "every time" rule for this one's vendor would change. */
export function ruleReach(transactionId: number, categoryId: number): Promise<number> {
  return request<{ others: number }>(`categories/transactions/${transactionId}/reach?category=${categoryId}`).then(
    (body) => body.others,
  );
}

/** Set a transaction's category, once or every time for its vendor. With null, clear the change. */
export function setTransactionCategory(
  transactionId: number,
  categoryId: number | null,
  everyTime: boolean,
): Promise<void> {
  return send<void>("PUT", `categories/transactions/${transactionId}`, {
    category_id: categoryId,
    every_time: everyTime,
  });
}

export function addGroup(name: string, countsAs: CountsAs): Promise<number> {
  return send<{ id: number }>("POST", "categories/groups", { name, counts_as: countsAs }).then((body) => body.id);
}

/** Rename a group, change what it counts as, or move it to a new place (1 is first). */
export function changeGroup(
  groupId: number,
  change: { name?: string; counts_as?: CountsAs; position?: number },
): Promise<void> {
  return send<void>("PUT", `categories/groups/${groupId}`, change);
}

export function addCategory(groupId: number, name: string): Promise<number> {
  return send<{ id: number }>("POST", "categories", { group_id: groupId, name }).then((body) => body.id);
}

export function renameCategory(categoryId: number, name: string): Promise<void> {
  return send<void>("PUT", `categories/${categoryId}`, { name });
}

export function removeVendorRule(ruleId: number): Promise<void> {
  return send<void>("DELETE", `categories/vendor-rules/${ruleId}`);
}

/** Send a bank label to a category; with null, to To sort. */
export function matchBankLabel(label: string, categoryId: number | null): Promise<void> {
  return send<void>("PUT", `categories/bank-labels/${encodeURIComponent(label)}`, { category_id: categoryId });
}
