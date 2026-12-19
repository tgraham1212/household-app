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

/** Requests sent to RentCast from this PC this month (requirement 13.7). */
export interface RentCastCount {
  this_month: number;
  /** RentCast's free requests a month. */
  free: number;
  /** The app sends no more than this many a month. */
  stop_at: number;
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
  rentcast: RentCastCount;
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
  /** An investment account's type, from its subtype or as the owner set it; null for others. */
  investment_type: InvestmentType | null;
  /** The owner chose the investment type, so a refresh leaves it alone. */
  investment_type_set_by_owner: boolean;
  balance: Amount | null;
  available: Amount | null;
  limit: Amount | null;
  /** The day the balance was read (ISO date), or null when none has been. */
  balance_on: string | null;
  /** How many transactions it holds (requirement 11.37). */
  transactions: number;
  /** Its month-end balances over the last 12 months, oldest first, ending with this month (10.13). */
  months: { month: string; balance: Amount }[];
  /** The change over those months, in percent to 0.1, or null when it cannot be told. */
  change: number | null;
}

/** One month of an account (requirement 10.28). In and out are null for an account with no transactions. */
export interface AccountMonth {
  /** "YYYY-MM". */
  month: string;
  in: Amount | null;
  out: Amount | null;
  /** The balance at the month's end; this month's is today's. */
  balance: Amount | null;
  /** The current month, so far. */
  so_far: boolean;
}

export interface AccountMonths {
  account_id: number;
  /** Newest first. */
  months: AccountMonth[];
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
  /** Where the category came from: the owner, a vendor rule, the bank's label, the vendor's usual category (a bank file's rows), or none. */
  category_from: "you" | "rule" | "bank" | "usual" | "none";
  /** How often it repeats, when it belongs to a recurring item. */
  repeats: Rhythm | null;
  pending: boolean;
  amount: Amount | null;
}

/** Which transactions a page holds (requirement 11.21). */
export type Show = "all" | "to_sort" | "recurring" | "one_time";

/** The Register's columns, each of which sorts the list (requirements 11.41, 11.42). */
export type RegisterColumn = "date" | "account" | "description" | "category" | "amount";
export type SortOrder = "asc" | "desc";

/** The Register's search, category filter and sort (requirements 11.40 to 11.42). An empty
 * search, no categories and newest first are the same as leaving them out. */
export interface RegisterNarrow {
  q?: string;
  /** Only these categories' transactions; none listed means every category. */
  categories?: readonly number[];
  sort?: RegisterColumn;
  order?: SortOrder;
}

/** The Register's search, categories and sort as the screen keeps them until the app locks
 * (requirement 11.44). */
export interface RegisterNarrowing {
  q: string;
  categories: readonly number[];
  sort: RegisterColumn;
  order: SortOrder;
}

export interface TransactionPage {
  /** The chosen account, or null when the page holds every account's transactions. */
  account: AccountName | null;
  /** Newest first. */
  transactions: Transaction[];
  /** How many there are with this filter, the search and the categories. */
  total: number;
  /** How many the account, Show and vendor hold before the search and the categories
   * (requirement 11.43). */
  of: number;
  /** How many are "To sort", whatever the filter. */
  to_sort: number;
  show: Show;
  page: number;
  pages: number;
  /** The date of the oldest transaction held, or null when there are none. */
  history_begins_on: string | null;
  /** The vendor the list is narrowed to, by its name, or null (requirement 11.36). */
  vendor: string | null;
}

/** The chosen transaction's vendor, in the same direction (requirement 11.35, Calc 4). */
export interface VendorHistory {
  vendor: string;
  /** The vendor's key, for `listTransactions`. */
  key: string;
  direction: "in" | "out";
  /** How many transactions, and the date of the first. */
  count: number;
  first_on: string | null;
  /** The median amount. */
  usual: Amount;
  /** How often it comes, when the recurring finder found a rhythm. */
  rhythm: Rhythm | null;
  /** The 12 months to this one, oldest first; this month so far. */
  months: { month: string; total: Amount }[];
  total: Amount;
  /** The 8 latest other transactions, newest first. */
  latest: Transaction[];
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

/** One account's transactions, or with null every account's together, narrowed by `show` and,
 * given a vendor's key and direction, to the vendor's transactions that way (requirement 11.36),
 * then searched, filtered by category and sorted (requirements 11.40 to 11.42). */
export function listTransactions(
  accountId: number | null,
  page = 1,
  show: Show = "all",
  vendor: { key: string; direction: "in" | "out" } | null = null,
  narrow: RegisterNarrow = {},
): Promise<TransactionPage> {
  const path = accountId === null ? "transactions" : `accounts/${accountId}/transactions`;
  const query = [`page=${page}`];
  if (show !== "all") query.push(`show=${show}`);
  if (vendor !== null) query.push(`vendor=${encodeURIComponent(vendor.key)}`, `direction=${vendor.direction}`);
  const q = narrow.q?.trim();
  if (q) query.push(`q=${encodeURIComponent(q)}`);
  if (narrow.categories?.length) query.push(`categories=${narrow.categories.join(",")}`);
  if (narrow.sort !== undefined && narrow.sort !== "date") query.push(`sort=${narrow.sort}`);
  if (narrow.order !== undefined) query.push(`order=${narrow.order}`);
  return request<TransactionPage>(`${path}?${query.join("&")}`);
}

export function getVendorHistory(transactionId: number): Promise<VendorHistory> {
  return request<VendorHistory>(`transactions/${transactionId}/vendor`);
}

export function getAccountMonths(accountId: number): Promise<AccountMonths> {
  return request<AccountMonths>(`accounts/${accountId}/months`);
}

export function listHoldings(): Promise<HoldingsAccount[]> {
  return request<{ accounts: HoldingsAccount[] }>("holdings").then((body) => body.accounts);
}

// -- investments (docs/investments.md) -----------------------------------------

/** Retirement gains are not taxed; Brokerage gains are (requirement 12.8). */
export const INVESTMENT_TYPES = ["retirement", "brokerage"] as const;
export type InvestmentType = (typeof INVESTMENT_TYPES)[number];

/** Which accounts a view covers: all of them, or one type. */
export type AccountChoice = "all" | InvestmentType;

/** Set an investment account's type. With null, it follows its subtype again. */
export function setInvestmentType(accountId: number, type: InvestmentType | null): Promise<void> {
  return send<void>("PUT", `accounts/${accountId}/investment-type`, { type });
}

/** A fund held today, for Settings › Account kinds (requirement 12.60). */
export interface Fund {
  security_id: number;
  symbol: string | null;
  name: string;
  /** The names of the accounts that hold it. */
  accounts: string[];
  value: Amount | null;
  /** The bank's own word for it, such as "mutual fund" or "etf". */
  reported: string | null;
  /** The kind the owner set, or with neither this nor a split, the bank's kind. */
  kind: FundKind | null;
  split: Split | null;
}

/** What the owner chooses for a fund: one kind, or null for the bank's kind, or a split. */
export type FundChoice = { kind: FundKind | null } | { split: Split };

/** Each fund held today, largest first. */
export function listFunds(): Promise<Fund[]> {
  return request<{ funds: Fund[] }>("funds").then((body) => body.funds);
}

/** Set a fund's kind or split it; refused with "Shares add up to 100%." unless a split's
 * shares add up to 100 (requirement 12.62). */
export function setFundKind(securityId: number, choice: FundChoice): Promise<void> {
  return send<void>("PUT", `funds/${securityId}/kind`, choice);
}

/** An investment account as the investment views name it. */
export interface InvestmentAccount {
  id: number;
  name: string;
  mask: string | null;
  institution: string | null;
  type: InvestmentType;
}

/** One holding rolled up across the accounts chosen. A figure not known is null. */
export interface HoldingRow {
  security_id: number;
  symbol: string | null;
  name: string;
  /** Exact decimal text. */
  shares: string;
  /** The latest close, as exact decimal text. */
  price: string | null;
  value: Amount | null;
  /** What the lots with a known cost were paid. */
  paid: Amount | null;
  gain: Amount | null;
  /** The gain as a percentage of what was paid, to 0.1. */
  gain_ratio: number | null;
  /** Lots left out of paid and gain because their cost is not known. */
  lots_without_cost: number;
  /** The change in value since the previous close. */
  change: Amount | null;
  accounts: InvestmentAccount[];
  /** Weekly closes over the last 2 years, oldest first; empty with no prices (requirement 12.47). */
  line: { on: string; close: string }[];
  /** What the bank's kind for its security makes it (requirement 12.49). */
  kind: BankKind;
}

/** What a holding is by the bank's kind for its security (requirement 12.49). */
export type BankKind = "cash" | "funds" | "single_stocks" | "bonds" | "other";

/** What the money is in: the bank's kind, or for a fund the kind the owner set (12.49, 12.60).
 * Kinds of the same value are listed in this order. */
export const HOLDING_KINDS = ["cash", "us_stocks", "international_stocks", "single_stocks", "bonds", "funds", "other"] as const;
export type HoldingKind = (typeof HOLDING_KINDS)[number];

/** The kinds the owner can set a fund to (requirement 12.60). */
export const FUND_KINDS = ["us_stocks", "international_stocks", "bonds", "cash", "other"] as const;
export type FundKind = (typeof FUND_KINDS)[number];

/** The kinds a split holds, each a whole-number share; the shares add up to 100 (12.61, 12.62). */
export const SPLIT_KINDS = ["us_stocks", "international_stocks", "bonds", "cash"] as const;
export type SplitKind = (typeof SPLIT_KINDS)[number];
export type Split = Record<SplitKind, number>;

/** One column of what the money is in: All, Retirement or Brokerage (requirement 12.49). */
export interface KindColumn {
  type: AccountChoice;
  value: Amount;
  /** In the first column's order, largest first; a kind with nothing in this column is left out. */
  kinds: { kind: HoldingKind; value: Amount; share: number | null }[];
}

export interface Holdings {
  as_of: string;
  accounts: AccountChoice;
  by: HoldingsBy;
  figures: {
    value: Amount;
    paid: Amount | null;
    gain: Amount | null;
    gain_ratio: number | null;
    lots_without_cost: number;
    change: Amount | null;
    /** The largest holding and its share of the value, in percent. */
    largest: { symbol: string | null; name: string; share: number | null } | null;
    cash: Amount;
    /** What the money is in, cash included: All, Retirement and Brokerage when All is chosen
     * and there are accounts of both types, else the one column (requirement 12.49). */
    what_it_is_in: KindColumn[];
  };
  /** Largest first. */
  rows: HoldingRow[];
  /** With `by` "account": each account with its own holdings and total. */
  groups: { account: InvestmentAccount; rows: HoldingRow[]; cash: Amount; total: Amount }[];
}

export type HoldingsBy = "holding" | "account";

export type Term = "short" | "long" | "no tax";

export interface Lot {
  /** The day bought; for a "before" lot, the day its account's history begins. */
  opened: string;
  before: boolean;
  shares: string;
  /** What the lot was paid in all, when known. */
  cost: Amount | null;
  value: Amount | null;
  gain: Amount | null;
  /** Its term if sold today. */
  term: Term;
  /** The day it becomes long term, for a Brokerage lot bought in the history. */
  long_term_from: string | null;
}

/** One holding opened (requirement 12.31). */
export interface Holding extends HoldingRow {
  /** The average price paid per share, as exact decimal text. */
  average_paid: string | null;
  gain_by_term: Record<Term, Amount>;
  /** 24 months of closes, oldest first. */
  prices: { on: string; close: string }[];
  buys: { on: string; price: string | null; shares: string; account_id: number }[];
  groups: { account: InvestmentAccount; lots: Lot[] }[];
}

export function getInvestmentHoldings(accounts: AccountChoice = "all", by: HoldingsBy = "holding"): Promise<Holdings> {
  return request<Holdings>(`investments/holdings?accounts=${accounts}&by=${by}`);
}

export function getHolding(securityId: number, accounts: AccountChoice = "all"): Promise<Holding> {
  return request<Holding>(`investments/holdings/${securityId}?accounts=${accounts}`);
}

export const INVESTMENT_PERIODS = ["3M", "6M", "YTD", "1Y", "2Y"] as const;
export type InvestmentPeriod = (typeof INVESTMENT_PERIODS)[number];

/** One account's row of the by-account table. */
export interface AccountPerformance {
  value: Amount | null;
  value_two_years_ago: Amount | null;
  put_in: Amount | null;
  gain: Amount | null;
  return_1y: number | null;
  return_2y: number | null;
  /** The 2-year return less the S&P 500's, in percentage points. */
  against: number | null;
  /** Its share of the value of all accounts, in percent. */
  share: number | null;
}

/** The accounts named by the check of the rebuilt value against the balances (12.18),
 * and the holdings far from the broker's value (12.46). */
export type PerformanceCheck =
  | { account: InvestmentAccount; day: string; rebuilt: Amount; balance: Amount }
  | { account: InvestmentAccount; holding: string; day: string; rebuilt: Amount; broker: Amount }
  | { account: InvestmentAccount; holding: string; below_zero: string }
  | { account: InvestmentAccount; unlisted: number };

export interface Performance {
  period: InvestmentPeriod;
  periods: InvestmentPeriod[];
  /** "all", "retirement", "brokerage" or an account's id. */
  accounts: string;
  choices: { value: string; label: string }[];
  start: string;
  end: string;
  /** The first day measured, when later than the start. */
  since: string | null;
  figures: {
    value: Amount | null;
    gain: Amount | null;
    put_in: Amount | null;
    return: number | null;
    return_1y: number | null;
    market: number | null;
    against: number | null;
    dividends: Amount | null;
  };
  chart: {
    days: string[];
    /** Each account's return since the start in percent, and its value in minor units, a day each. */
    lines: { account: InvestmentAccount; returns: (number | null)[]; values: (number | null)[] }[];
    /** The S&P 500's return since the start, a day each. */
    market: (number | null)[];
  };
  breakdown: { start: Amount; put_in: Amount; dividends: Amount; price_changes: Amount; end: Amount } | null;
  by_account: {
    groups: { type: InvestmentType; accounts: (AccountPerformance & { account: InvestmentAccount })[] }[];
    market: { return_1y: number | null; return_2y: number | null };
    total: AccountPerformance;
  };
  checks: PerformanceCheck[];
}

export function getPerformance(period: InvestmentPeriod = "2Y", accounts = "all"): Promise<Performance> {
  return request<Performance>(`investments/performance?period=${period}&accounts=${accounts}`);
}

export type TermChoice = "any" | "long" | "short";
/** Trades with a gain, with a loss or none, or any (requirement 12.56). */
export type GainChoice = "any" | "gains" | "losses";
/** The columns of Trades sold, each of which sorts the list in the screen (requirement 12.57). */
export type TradesColumn =
  | "symbol"
  | "account"
  | "bought"
  | "sold"
  | "held"
  | "shares"
  | "paid"
  | "sold_for"
  | "gain"
  | "return"
  | "term";

/** The Trades search, gain choice and sort as the screen keeps them until the app locks
 * (requirement 12.59). The engine narrows by `q` and `gain`; the screen sorts. */
export interface TradesNarrowing {
  q: string;
  gain: GainChoice;
  sort: TradesColumn;
  order: SortOrder;
}
/** "last-2-years" or a year such as "2026". */
export type SoldChoice = string;

export interface Trade {
  symbol: string | null;
  name: string;
  account: InvestmentAccount;
  bought: string;
  /** Sold from a "before" lot, so bought on or before `bought`. */
  before: boolean;
  sold: string;
  days_held: number;
  shares: string;
  paid: Amount | null;
  sold_for: Amount;
  gain: Amount | null;
  return: number | null;
  term: Term | "unknown";
}

export interface TradeGroup {
  name: string;
  count: number;
  with_gain: number;
  gain: Amount;
  left_out: number;
  average_return: number | null;
  average_days: number | null;
}

export interface YearTax {
  year: number;
  short_gain: Amount;
  long_gain: Amount;
  carried_in: Amount;
  taxed_short: Amount;
  taxed_long: Amount;
  tax: Amount;
  off_income: Amount;
  saved: Amount;
  carried_out: Amount;
  left_out: number;
  /** The Brokerage trades sold that year. */
  trades: number;
}

export interface SoonLot {
  symbol: string | null;
  account: InvestmentAccount;
  bought: string;
  shares: string;
  long_term_from: string;
  days: number;
  gain: Amount;
  tax_now: Amount;
  tax_then: Amount;
}

export interface Trades {
  accounts: AccountChoice;
  term: TermChoice;
  sold: SoldChoice;
  /** The years with a sale, newest first. */
  years: number[];
  figures: {
    gain: Amount;
    count: number;
    sales: number;
    with_gain: number;
    share_with_gain: number | null;
    average_gain: number | null;
    average_loss: number | null;
    average_days: number | null;
    taxable_long: Amount;
    taxable_short: Amount;
    /** Trades left out of the gain because their cost is not known. */
    left_out: number;
  };
  /** The search and gain choice the trades were narrowed by (requirements 12.55, 12.56). */
  q: string;
  gain: GainChoice;
  /** How many trades the account, term and year choices hold before the search and the gain
   * choice (requirement 12.58). */
  of: number;
  /** Newest first. */
  trades: Trade[];
  total: { paid: Amount; sold_for: Amount; gain: Amount };
  groups: TradeGroup[];
  /** Brokerage only, whatever the filters; newest year first. */
  taxes: YearTax[];
  soon: SoonLot[];
  rates: TaxRates;
}

export function getTrades(
  accounts: AccountChoice = "all",
  term: TermChoice = "any",
  sold: SoldChoice = "last-2-years",
  narrow: { q?: string; gain?: GainChoice } = {},
): Promise<Trades> {
  const query = [`accounts=${accounts}`, `term=${term}`, `sold=${sold}`];
  const q = narrow.q?.trim();
  if (q) query.push(`q=${encodeURIComponent(q)}`);
  if (narrow.gain !== undefined && narrow.gain !== "any") query.push(`gain=${narrow.gain}`);
  return request<Trades>(`investments/trades?${query.join("&")}`);
}

/** The owner's tax rates in percent, as exact decimal text. */
export interface TaxRates {
  income: string;
  long_term: string;
  state: string;
  defaults: { income: string; long_term: string; state: string };
}

export type NewTaxRates = Pick<TaxRates, "income" | "long_term" | "state">;

export function getTaxRates(): Promise<TaxRates> {
  return request<TaxRates>("settings/tax-rates");
}

/** Keep new tax rates, or with "defaults" put back 22, 15 and 5. */
export function setTaxRates(rates: NewTaxRates | "defaults"): Promise<TaxRates> {
  return send<TaxRates>("PUT", "settings/tax-rates", rates === "defaults" ? { defaults: true } : rates);
}

// -- projections (docs/projections.md) ------------------------------------------

/** The projections' assumptions, each a percent a year as exact text (requirement 14.19). */
export interface AssumptionValues {
  return_low: string;
  return_expected: string;
  return_high: string;
  raise: string;
  inflation: string;
  /** Where a usual month's cash growth goes in the long term. */
  left_over: "cash" | "investments";
}

export interface Assumptions extends AssumptionValues {
  defaults: AssumptionValues;
}

export function getAssumptions(): Promise<Assumptions> {
  return request<Assumptions>("settings/assumptions");
}

/** Keep new assumptions, or with "defaults" put back 4.5, 7.5, 9.5, 3.5, 2.5 and cash. */
export function setAssumptions(values: AssumptionValues | "defaults"): Promise<Assumptions> {
  return send<Assumptions>("PUT", "settings/assumptions", values === "defaults" ? { defaults: true } : values);
}

/** A spending transaction's kind (requirement 14.1). */
export type SpendingKind = "scheduled" | "everyday" | "one_time";

/** One of the six kinds of a usual month's spending. */
export interface UsualPart {
  kind: SpendingKind;
  essential: boolean;
  amount: Amount;
}

/** Projections › Monthly (Calc 18). */
export interface Monthly {
  today: string;
  /** The whole months the usual month rests on, 0 to 12. */
  months_used: number;
  /** Null when there is not yet a whole month of history. */
  usual: null | {
    income: Amount;
    spending: Amount;
    essential: Amount;
    left_over: Amount;
    /** Left over as a percent of income, to 0.1; null when there is no income. */
    left_over_percent: number | null;
    to_investments: Amount;
    cash_growth: Amount;
    /** Scheduled, everyday and one-time Essential, then the same Discretionary. */
    parts: UsualPart[];
  };
  set_aside: Amount | null;
  cushion: {
    cash: Amount;
    /** Cash over a month of essential spending, to 0.1. */
    months: number | null;
    /** 3 months of essential spending, the line on the cash chart. */
    line: Amount | null;
  };
  /** The last 12 whole months as posted, then this month and the 5 after it ahead. */
  months: {
    month: string;
    ahead: boolean;
    income: Amount;
    scheduled: Amount;
    everyday: Amount;
    one_time: Amount;
  }[];
  /** Today, then each of the next 12 month ends, with the bills less often than monthly. */
  cash_ahead: { on: string; cash: Amount; bills: { name: string; amount: Amount }[] }[];
  /** One-time costs of 250.00 or more one by one, largest first, then the rest by category. */
  one_time: {
    rows: {
      /** Null for a row of smaller costs grouped by category. */
      on: string | null;
      name: string;
      category: string | null;
      essential: boolean;
      count: number;
      amount: Amount;
    }[];
    total: Amount;
  };
  /** Loans whose payment was not found in spending and was added as a bill (14.5). */
  added_loans: string[];
}

export function getMonthly(): Promise<Monthly> {
  return request<Monthly>("projections/monthly");
}

export type LongTermPart = "cash" | "investments" | "retirement" | "homes" | "debts" | "other";

export const LONG_TERM_PARTS: LongTermPart[] = ["cash", "investments", "retirement", "homes", "debts", "other"];

/** A figure ahead: expected, low and high, and the expected in today's dollars. */
export interface Projected {
  expected: Amount;
  low: Amount;
  high: Amount;
  today_dollars: Amount;
}

/** Projections › Long term (Calc 19). */
export interface LongTerm {
  today: string;
  /** The assumptions these figures used. */
  assumptions: AssumptionValues;
  /** A usual month today; null when there is not yet a whole month of history. */
  usual: { income: Amount; spending: Amount } | null;
  /** Money put in a year, continuing at the last 12 months' level. */
  contributions: { investments: Amount; retirement: Amount };
  /** Today (years 0) and each year after, to 20. */
  points: { years: number; on: string; net_worth: Projected; parts: Record<LongTermPart, Projected> }[];
  /** YYYY-MM, or null with no loan on a schedule. */
  mortgage_paid_off: string | null;
  /** The first year, counted from today, whose cash is below 0. */
  cash_below_zero: number | null;
  /** Parts held at today's value, by name. */
  held: { name: string; why: "no_schedule" | "no_growth" }[];
  /** A home's growth comes from Zillow's index, so Zillow is named. */
  zillow: boolean;
}

export function getLongTerm(): Promise<LongTerm> {
  return request<LongTerm>("projections/long-term");
}

// -- assets and real estate ---------------------------------------------------

export type NetWorthPeriod = "1Y" | "2Y" | "All";

/** A row of the net worth table: what it adds at each column's month end, signed. */
export interface NetWorthRow {
  label: string;
  kind: "bank" | "investments" | "property" | "cards" | "loan";
  values: (Amount | null)[];
  change: Amount | null;
}

/** A part of net worth held at its earliest figure on some days of the period (13.28). */
export interface HeldPart {
  name: string;
  kind: "account" | "loan" | "investment" | "property";
  /** The first day whose figure is worked out; null when none is. */
  worked_out_from: string | null;
}

export interface NetWorthMonth {
  /** The month end, or today for the month to date. */
  on: string;
  change: Amount;
  saved: Amount;
  markets: Amount;
  home_values: Amount;
}

export interface NetWorth {
  period: NetWorthPeriod;
  today: string;
  net_worth: Amount;
  change: Amount;
  change_percent: number | null;
  saved: Amount;
  markets: Amount;
  home_values: Amount;
  /** The month end before the first month shown. */
  start: { on: string; net_worth: Amount };
  /** Each month end of the period, the last being today. */
  month_ends: { on: string; net_worth: Amount }[];
  months: NetWorthMonth[];
  /** Up to 5 month ends, the first and the last included. */
  table: { on: string[]; rows: NetWorthRow[] };
  held: HeldPart[];
  /** A value moved by Zillow's index is shown, so Zillow is named. */
  zillow: boolean;
}

export function getNetWorth(period: NetWorthPeriod = "2Y"): Promise<NetWorth> {
  return request<NetWorth>(`assets/net-worth?period=${period}`);
}

export interface Loan {
  id: number;
  name: string;
  /** The property the loan is linked to. */
  property: string | null;
  owed: Amount | null;
  /** Percent a year, as exact decimal text. */
  rate: string | null;
  principal_and_interest: Amount | null;
  escrow: Amount | null;
  payment: Amount | null;
  next_due_on: string | null;
  /** The month it is paid off, YYYY-MM. */
  paid_off: string | null;
  years: { year: number; principal: Amount; interest: Amount }[];
}

export interface Card {
  id: number;
  name: string;
  owed: Amount | null;
  statement: Amount | null;
  minimum: Amount | null;
  due_on: string | null;
  /** Percent a year, as exact decimal text. */
  rate: string | null;
}

export interface Debts {
  /** The loan linked to the primary residence first, then by amount owed. */
  loans: Loan[];
  cards: Card[];
  cards_owed: Amount;
}

export function getDebts(): Promise<Debts> {
  return request<Debts>("assets/debts");
}

export type PropertyUse = "primary" | "second";
export type ValueSource = "rentcast" | "own";

/** What the owner enters for a property (requirement 13.1). */
export interface PropertyFields {
  name: string;
  use: PropertyUse;
  street: string;
  city: string;
  state: string;
  zip: string;
  value_source: ValueSource;
  beds: number | null;
  /** Exact text, such as "2.5". */
  baths: string | null;
  square_feet: number | null;
  /** YYYY-MM. */
  bought_in: string | null;
  own_value_minor: number | null;
  loan_account_id: number | null;
}

export interface Property extends Omit<PropertyFields, "own_value_minor"> {
  id: number;
  own_value: Amount | null;
  value: Amount | null;
  estimate: { on: string; value: Amount; low: Amount | null; high: Amount | null } | null;
  owed: Amount | null;
  equity: Amount | null;
  /** The ZIP code's 10-year stretches in percent a year: slowest, typical and fastest. */
  growth: { slowest: number; typical: number; fastest: number } | null;
  /** Zillow's index is held for its ZIP code. */
  indexed: boolean;
}

export interface Properties {
  properties: Property[];
  /** The loan accounts a property can be linked to. */
  loans: { id: number; name: string }[];
  zillow: boolean;
}

export function getProperties(): Promise<Properties> {
  return request<Properties>("properties");
}

export function addProperty(fields: PropertyFields): Promise<number> {
  return send<{ id: number }>("POST", "properties", fields).then((body) => body.id);
}

/** Replace what the owner entered for a property; its estimates are kept. */
export function changeProperty(propertyId: number, fields: PropertyFields): Promise<void> {
  return send<void>("PUT", `properties/${propertyId}`, fields);
}

/** Remove a property and its estimates; the loan account is untouched. */
export function removeProperty(propertyId: number): Promise<void> {
  return send<void>("DELETE", `properties/${propertyId}`);
}

// -- older history from a bank's file (docs/statement-import.md) -------------------

/** One import of a bank's file into one account (requirement 10.24). Days are YYYY-MM-DD. */
export interface HistoryImport {
  id: number;
  first_day: string;
  last_day: string;
  transactions: number;
  imported_on: string;
}

/** One bank or card account in Settings › History (requirement 10.25). */
export interface HistoryAccount {
  id: number;
  name: string;
  institution: string;
  mask: string;
  kind: AccountKind;
  /** The first and last day of the transactions Plaid gave; null when it gave none. */
  plaid_from: string | null;
  plaid_to: string | null;
  imports: HistoryImport[];
  /** The earliest day the account holds, from Plaid or an import. */
  begins_on: string | null;
}

export interface History {
  /** The month scale every bar shares, YYYY-MM: from the earliest month any account
   * holds, and at least 24 months back, to this month. */
  from_month: string;
  to_month: string;
  accounts: HistoryAccount[];
}

/** What one import did to one account (requirements 10.18 to 10.23). */
export interface ImportedAccount {
  account_id: number;
  name: string;
  mask: string;
  added: number;
  /** Imported before, so skipped. */
  repeats: number;
  /** With no amount that could be read, so skipped. */
  unreadable: number;
  /** How many took the vendor's usual category, and how many wait in To sort. */
  usual_category: number;
  to_sort: number;
  first_day: string | null;
  last_day: string | null;
  balance: { state: "agrees" | "off" | "unknown"; off_minor: number | null; on: string | null };
}

export interface ImportResult {
  accounts: ImportedAccount[];
  /** Accounts in the file left out: none of the owner's matched, or several did. */
  skipped: { mask: string; reason: "none" | "several"; matches: number }[];
}

export function getHistory(): Promise<History> {
  return request<History>("accounts/history");
}

/** A file's bytes as base64 text, the form the engine takes them in. */
function base64Of(bytes: ArrayBuffer): string {
  const all = new Uint8Array(bytes);
  let binary = "";
  for (let at = 0; at < all.length; at += 0x8000) {
    binary += String.fromCharCode(...all.subarray(at, at + 0x8000));
  }
  return btoa(binary);
}

/** Import the bank's file the owner chose. Its bytes are sent as they are: an OFX 1 file is
 * often Windows-1252, and only the engine reads the header that says so. */
export async function importStatement(file: Blob): Promise<ImportResult> {
  const text = base64Of(await file.arrayBuffer());
  return send<ImportResult>("POST", "accounts/history/imports", { file: text }, SLOW_TIMEOUT_MS);
}

/** Remove an import: its transactions and any category given to them. */
export function removeImport(importId: number): Promise<void> {
  return send<void>("DELETE", `accounts/history/imports/${importId}`, undefined, SLOW_TIMEOUT_MS);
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
  /** What was read of home values, and what was not; absent or null when there was nothing to say. */
  home_values?: string | null;
}

export type RefreshState =
  | { state: "idle" }
  | { state: "running"; institution: string | null; step?: string | null }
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
  /** The days after today it is due, to the end of the 12th month from this one (requirement 11.33). */
  due: string[];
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
  /** How many transactions are still to sort, by the Register's rule (requirement 11.39). */
  to_sort_count: number;
  /** The 10 newest of them. */
  latest_to_sort: Transaction[];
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
  /** Income by source over the same 12 months (requirement 11.15). */
  income: IncomeSources;
}

/** One day of the calendar (requirements 11.16 and 11.30). */
export interface CalendarDay {
  on: string;
  spent: Amount;
  /** The spending of each spending group that spent that day, in the owner's order. */
  groups: { group_id: number; spent: Amount }[];
  /** Spending not yet in a category. */
  to_sort: Amount;
  /** The money that came in that day. */
  income: Amount;
  /** Recurring bills (items that count as spending) next due that day; 0 except on days after
   * today in the current month. */
  due: number;
}

/** A transaction of the calendar's month, with what it counts as. */
export interface CalendarTransaction extends Transaction {
  counts_as: CountsAs;
  /** Its category's group, or null while it is to sort. */
  group_id: number | null;
}

export interface CalendarMonth {
  month: string;
  today: string;
  days: CalendarDay[];
  total: Amount;
  before: string | null;
  after: string | null;
  history_begins_on: string | null;
  /** Every transaction of the month, newest first (requirement 11.29). */
  transactions: CalendarTransaction[];
  /** The spending groups in the owner's order, which sets their colours (requirement 11.18). */
  groups: { id: number; name: string }[];
  /** Null until there is a whole month of history (requirement 11.31). */
  usual_month: Amount | null;
  usual_rests_on: number;
  /** The usual month added up evenly by day, one figure for each day; null with no usual month. */
  usual_to_day: Amount[] | null;
  /** The last day counted: today in the current month, else the month's last day. */
  through: string;
  /** Spending still to come this month; null except in the current month. */
  still_to_come: Amount | null;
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

/** Income from each source by month, shared by the Year grid and By category's Income. */
export interface IncomeSources {
  sources: ({ source: string } & MonthsRow)[];
  total: MonthsRow;
  /** Null when nothing has come in. */
  latest_month: string | null;
  /** The deposits of the latest month, newest first. */
  latest_deposits: Transaction[];
}

/** By category with Income chosen (requirement 11.19). */
export interface Income extends IncomeSources {
  months: string[];
  /** The deposits of the 12 months, newest first. */
  deposits: Transaction[];
  /** Null until there is a whole month of history. */
  usual_month: Amount | null;
  usual_rests_on: number;
}

export interface Recurring {
  in_a_month: Amount;
  out_a_month: Amount;
  groups: { rhythm: Rhythm; items: RecurringItem[] }[];
  /** Vendors that look recurring and wait for the owner's word. */
  to_sort: RecurringItem[];
  /** How many recurring items count as spending (requirement 11.32). */
  bills: number;
  /** The bills due on the 30 days after today: what they come to, how many, and the last day. */
  due_soon: { amount: Amount; count: number; through: string };
  /** The 12 calendar months from this one, each with the bills due after today (requirement 11.34). */
  months_ahead: { month: string; bills: Amount }[];
}

export interface CategoryGroup {
  id: number;
  name: string;
  counts_as: CountsAs;
  /** Each category with its settings (requirement 11.28). */
  categories: { id: number; name: string; essential: boolean; everyday: boolean }[];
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

/** Mark a category Essential or Discretionary, and Everyday or not (requirement 11.28). */
export function setCategorySettings(
  categoryId: number,
  settings: { essential?: boolean; everyday?: boolean },
): Promise<void> {
  return send<void>("PUT", `categories/${categoryId}`, settings);
}

export function removeVendorRule(ruleId: number): Promise<void> {
  return send<void>("DELETE", `categories/vendor-rules/${ruleId}`);
}

/** Send a bank label to a category; with null, to To sort. */
export function matchBankLabel(label: string, categoryId: number | null): Promise<void> {
  return send<void>("PUT", `categories/bank-labels/${encodeURIComponent(label)}`, { category_id: categoryId });
}
