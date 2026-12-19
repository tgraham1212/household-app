// What the app shows while a profile is open: the header with its tabs, the
// refresh line, Settings and Lock, and the view that is chosen. Every section
// and view comes from the one table in menu.ts; a view not built yet says so
// (requirement 7.19). This component keeps only what spans views: accounts,
// connections and the refresh line. Each view asks the engine for its own data
// through useEngine, and asks again when a refresh ends. When the profile is
// locked, App drops this component and everything it held (requirement 8.13).

import { useCallback, useEffect, useRef, useState } from "react";

import {
  addCategory,
  addGroup,
  changeGroup,
  connectInstitution,
  getByCategory,
  getCalendar,
  getCategories,
  getAssumptions,
  getDebts,
  getLongTerm,
  getMonthly,
  getHolding,
  getIncome,
  getInvestmentHoldings,
  getNetWorth,
  getOverview,
  getPerformance,
  getProperties,
  getHistory,
  importStatement,
  removeImport,
  type History,
  getTaxRates,
  getTrades,
  getRecurring,
  getYearGrid,
  markVendor,
  addProperty,
  changeProperty,
  removeProperty,
  matchBankLabel,
  removeVendorRule,
  renameCategory,
  ruleReach,
  setTransactionCategory,
  listAccounts,
  listFunds,
  listConnections,
  getAccountMonths,
  listHoldings,
  getVendorHistory,
  listTransactions,
  Refusal,
  refreshConnections,
  renewConnection,
  setAccountKind,
  setFundKind,
  setInvestmentType,
  setAssumptions,
  setCategorySettings,
  setTaxRates,
  takeOverConnections,
  type Account,
  type Fund,
  type AccountMonths,
  type Assumptions,
  type LongTerm,
  type Monthly,
  type AccountChoice,
  type AccountKind,
  type ByCategory,
  type CalendarMonth,
  type Categories,
  type Connections,
  type Debts,
  type Holding,
  type Holdings,
  type HoldingsBy,
  type NetWorth,
  type NetWorthPeriod,
  type Income,
  type InvestmentPeriod,
  type InvestmentType,
  type Performance,
  type Properties,
  type Overview,
  type Recurring,
  type RegisterNarrowing,
  type Show,
  type SoldChoice,
  type Status,
  type TakenOver,
  type TaxRates,
  type TermChoice,
  type Trades,
  type TradesNarrowing,
  type TransactionPage,
  type YearGrid,
} from "./api/client";
import { useEngine } from "./api/useEngine";
import styles from "./App.module.css";
import { AppHeader } from "./components/AppHeader";
import { NotBuilt } from "./components/NotBuilt";
import { Notice } from "./components/Notice";
import { type Period, PeriodChoice } from "./components/PeriodChoice";
import { RefreshLine } from "./components/RefreshLine";
import { AccountKindsScreen } from "./screens/AccountKindsScreen";
import { AssumptionsScreen } from "./screens/AssumptionsScreen";
import { ByCategoryIncome } from "./screens/ByCategoryIncome";
import { ByCategoryChoice, ByCategoryScreen, type ByCategoryPick } from "./screens/ByCategoryScreen";
import { CalendarScreen, CalendarStepper } from "./screens/CalendarScreen";
import { CategoriesScreen } from "./screens/CategoriesScreen";
import { DebtsScreen } from "./screens/DebtsScreen";
import { HistoryScreen } from "./screens/HistoryScreen";
import { LongTermScreen } from "./screens/LongTermScreen";
import { MonthlyScreen } from "./screens/MonthlyScreen";
import { NetWorthChoice, NetWorthScreen } from "./screens/NetWorthScreen";
import { OverviewScreen } from "./screens/OverviewScreen";
import { RealEstateScreen } from "./screens/RealEstateScreen";
import { RecurringScreen } from "./screens/RecurringScreen";
import { YearGridScreen } from "./screens/YearGridScreen";
import { AccountsScreen, type AccountDetail } from "./screens/AccountsScreen";
import { ConnectionsScreen } from "./screens/ConnectionsScreen";
import { HoldingsChoice, HoldingsScreen } from "./screens/HoldingsScreen";
import { PerformanceChoice, PerformanceScreen } from "./screens/PerformanceScreen";
import { TRADES_UNNARROWED, TradesChoice, TradesScreen } from "./screens/TradesScreen";
import { StatusScreen } from "./screens/StatusScreen";
import {
  AccountPicker,
  REGISTER_UNNARROWED,
  RegisterFilters,
  RegisterVendor,
  TransactionsScreen,
} from "./screens/TransactionsScreen";
import { FIRST_PLACE, firstView, isBuilt, knownPlace, SECTIONS, SETTINGS } from "./menu";
import { usePlaceHistory } from "./placeHistory";

/** How often the connections are asked about while a refresh or a link is under way. */
export const WORK_EVERY_MS = 2000;

function busy(state: Connections | null): boolean {
  return state !== null && (state.refresh.state === "running" || state.linking.state === "waiting");
}

export interface SignedInProps {
  status: Status;
  onLock: () => void;
}

export function SignedIn({ status, onLock }: SignedInProps) {
  // The places visited, for the mouse's back and forward buttons. Only section and view.
  const { place: requested, go: goTo } = usePlaceHistory(FIRST_PLACE);
  // A view that has gone, such as the old Income view, opens its tab's first view.
  const place = knownPlace(requested);
  const [problem, setProblem] = useState<string | null>(null);
  const [accounts, setAccounts] = useState<Account[] | null>(null);
  const [connections, setConnections] = useState<Connections | null>(null);
  const [chosenId, setChosenId] = useState<number | null>(null);
  const [detail, setDetail] = useState<AccountDetail>(null);
  const [accountMonths, setAccountMonths] = useState<AccountMonths | null>(null);
  // Counts the refreshes that have ended, so that open views ask again.
  const [refreshed, setRefreshed] = useState(0);
  // Counts the owner's own changes (categories, marks), so that open views ask again.
  const [changes, setChanges] = useState(0);
  // The Overview opens on the month to date (requirement 11.23).
  const [period, setPeriod] = useState<Period>("MTD");
  // The Register opens on all accounts together; a null id is all of them. Its search,
  // categories and sort stay set until the app locks, when this screen is dropped (11.44).
  const [registerAt, setRegisterAt] = useState<{
    id: number | null;
    page: number;
    show: Show;
    vendor: { key: string; direction: "in" | "out" } | null;
    narrow: RegisterNarrowing;
  }>({
    id: null,
    page: 1,
    show: "all",
    vendor: null,
    narrow: REGISTER_UNNARROWED,
  });
  const [registerRow, setRegisterRow] = useState<number | null>(null);
  // Cash flow's own choices: the calendar's month (none is this month), and By category's
  // group, category or Income (none is the first spending group).
  const [calendarAt, setCalendarAt] = useState<string | null>(null);
  const [byPick, setByPick] = useState<ByCategoryPick | null>(null);
  const [takenOver, setTakenOver] = useState<Pick<TakenOver, "taken" | "refused"> | null>(null);
  // Investments' own choices. Holdings opens on every account, a row a holding,
  // none opened; Performance on 2 years of every account; Trades on every
  // account, any term, sold in the last 2 years.
  const [holdingsAt, setHoldingsAt] = useState<{ accounts: AccountChoice; by: HoldingsBy; openedId: number | null }>({
    accounts: "all",
    by: "holding",
    openedId: null,
  });
  const [performanceAt, setPerformanceAt] = useState<{ period: InvestmentPeriod; accounts: string }>({
    period: "2Y",
    accounts: "all",
  });
  // Assets › Net worth opens on 2 years (requirement 13.26).
  const [netWorthPeriod, setNetWorthPeriod] = useState<NetWorthPeriod>("2Y");
  // Its search, gain choice and sort stay set until the app locks (12.59).
  const [tradesAt, setTradesAt] = useState<{ accounts: AccountChoice; term: TermChoice; sold: SoldChoice; narrow: TradesNarrowing }>({
    accounts: "all",
    term: "any",
    sold: "last-2-years",
    narrow: TRADES_UNNARROWED,
  });
  const narrowTrades = (narrow: TradesNarrowing) => setTradesAt({ ...tradesAt, narrow });

  // A refusal is shown in the engine's own words; anything else means the engine did not answer.
  const failed = useCallback((error: unknown) => {
    setProblem(error instanceof Refusal ? error.message : "The engine did not answer. Try again.");
  }, []);

  // Moving to another screen, by a tab or by the mouse's back and forward buttons,
  // clears the last problem. A view's own loading comes after, so its problem stays.
  useEffect(() => setProblem(null), [place.section, place.view]);

  const loadAccounts = useCallback(() => listAccounts().then(setAccounts, failed), [failed]);
  const loadConnections = useCallback(() => listConnections().then(setConnections, failed), [failed]);

  useEffect(() => {
    void loadAccounts();
    void loadConnections();
  }, [loadAccounts, loadConnections]);

  // The first account is chosen until the owner chooses another.
  useEffect(() => {
    if (accounts && accounts.length > 0 && !accounts.some((account) => account.id === chosenId)) {
      setChosenId(accounts[0].id);
    }
  }, [accounts, chosenId]);

  // The chosen account's transactions, or its positions.
  const chosen = accounts?.find((account) => account.id === chosenId) ?? null;
  useEffect(() => {
    if (!chosen || place.section !== "assets") return;
    let current = true;
    setDetail(null);
    setAccountMonths(null);
    getAccountMonths(chosen.id).then((found) => current && setAccountMonths(found), failed);
    if (chosen.kind === "investment") {
      listHoldings().then((found) => {
        const account = found.find((candidate) => candidate.id === chosen.id);
        if (current && account) setDetail({ kind: "holdings", account });
      }, failed);
    } else {
      listTransactions(chosen.id, 1).then((page) => current && setDetail({ kind: "transactions", page }), failed);
    }
    return () => {
      current = false;
    };
  }, [chosen, place.section, failed]);

  const shown = `${place.section}/${place.view}`;
  const asked = refreshed + changes;
  const registerPage = useEngine<TransactionPage>(
    shown === "cash-flow/register"
      ? () => listTransactions(registerAt.id, registerAt.page, registerAt.show, registerAt.vendor, registerAt.narrow)
      : null,
    [registerAt.id, registerAt.page, registerAt.show, registerAt.vendor, registerAt.narrow, asked],
    failed,
  );
  const holdings = useEngine<Holdings>(
    shown === "investments/holdings" ? () => getInvestmentHoldings(holdingsAt.accounts, holdingsAt.by) : null,
    [holdingsAt.accounts, holdingsAt.by, asked],
    failed,
  );
  const openedId = holdingsAt.openedId;
  const opened = useEngine<Holding>(
    shown === "investments/holdings" && openedId !== null ? () => getHolding(openedId, holdingsAt.accounts) : null,
    [openedId, holdingsAt.accounts, asked],
    failed,
  );
  const performance = useEngine<Performance>(
    shown === "investments/performance" ? () => getPerformance(performanceAt.period, performanceAt.accounts) : null,
    [performanceAt.period, performanceAt.accounts, asked],
    failed,
  );
  const trades = useEngine<Trades>(
    shown === "investments/trades"
      ? () => getTrades(tradesAt.accounts, tradesAt.term, tradesAt.sold, { q: tradesAt.narrow.q, gain: tradesAt.narrow.gain })
      : null,
    // The sort is the screen's own: a new sort asks the engine nothing.
    [tradesAt.accounts, tradesAt.term, tradesAt.sold, tradesAt.narrow.q, tradesAt.narrow.gain, asked],
    failed,
  );
  const netWorth = useEngine<NetWorth>(
    shown === "assets/net-worth" ? () => getNetWorth(netWorthPeriod) : null,
    [netWorthPeriod, asked],
    failed,
  );
  const debts = useEngine<Debts>(shown === "assets/debts" ? getDebts : null, [asked], failed);
  // The funds are asked for only while Settings › Account kinds is shown, and again after a change.
  const funds = useEngine<Fund[]>(shown === "settings/account-kinds" ? listFunds : null, [asked], failed);
  const properties = useEngine<Properties>(shown === "settings/real-estate" ? getProperties : null, [asked], failed);
  const taxRates = useEngine<TaxRates>(shown === "settings/assumptions" ? getTaxRates : null, [asked], failed);
  const assumptions = useEngine<Assumptions>(shown === "settings/assumptions" ? getAssumptions : null, [asked], failed);
  // A projections view not built yet asks the engine nothing.
  const built = isBuilt(place.section, place.view);
  const monthly = useEngine<Monthly>(shown === "projections/monthly" && built ? getMonthly : null, [asked], failed);
  const longTerm = useEngine<LongTerm>(shown === "projections/long-term" && built ? getLongTerm : null, [asked], failed);
  const history = useEngine<History>(shown === "settings/history" && built ? getHistory : null, [asked], failed);
  const overview = useEngine<Overview>(
    shown === "overview/overview" ? () => getOverview(period) : null,
    [period, asked],
    failed,
  );
  const recurring = useEngine<Recurring>(shown === "cash-flow/recurring" ? getRecurring : null, [asked], failed);
  const categoryChoices = useEngine<Categories>(
    shown === "settings/categories" ||
      shown === "cash-flow/register" ||
      shown === "cash-flow/by-category" ||
      shown === "overview/overview"
      ? getCategories
      : null,
    [asked],
    failed,
  );
  const yearGrid = useEngine<YearGrid>(shown === "cash-flow/year-grid" ? getYearGrid : null, [asked], failed);
  const calendar = useEngine<CalendarMonth>(
    shown === "cash-flow/calendar" ? () => getCalendar(calendarAt ?? undefined) : null,
    [calendarAt, asked],
    failed,
  );
  const firstSpending = categoryChoices?.groups.find((group) => group.counts_as === "spending");
  const pick: ByCategoryPick | null = byPick ?? (firstSpending ? { kind: "group", id: firstSpending.id } : null);
  const income = useEngine<Income>(
    shown === "cash-flow/by-category" && pick?.kind === "income" ? getIncome : null,
    [asked],
    failed,
  );
  const byCategory = useEngine<ByCategory>(
    shown === "cash-flow/by-category" && pick && pick.kind !== "income" ? () => getByCategory(pick) : null,
    [pick?.kind, pick && pick.kind !== "income" ? pick.id : null, asked],
    failed,
  );
  /** An owner's change was saved: what the views show is asked for again. */
  const changed = () => setChanges((count) => count + 1);

  // While a refresh or a link is under way, keep asking how it is going. When
  // it ends, what the views hold is asked for again.
  const working = busy(connections);
  useEffect(() => {
    if (!working) return;
    const timer = setInterval(() => {
      listConnections().then(setConnections, failed);
    }, WORK_EVERY_MS);
    return () => clearInterval(timer);
  }, [working, failed]);

  // When the work ends, the accounts and every open view are asked for again.
  const wasWorking = useRef(false);
  useEffect(() => {
    if (wasWorking.current && !working) {
      void loadAccounts();
      setRefreshed((count) => count + 1);
    }
    wasWorking.current = working;
  }, [working, loadAccounts]);

  const act = (work: Promise<Connections>) => {
    setProblem(null);
    work.then(setConnections, failed);
  };

  const go = (section: string, view?: string) => {
    setProblem(null);
    goTo({ section, view: view ?? firstView(section) });
  };

  const list = connections?.connections ?? [];
  const times = list.map((connection) => connection.refreshed_at).filter((at): at is string => at !== null);
  const refreshedAt = times.length > 0 ? times.reduce((a, b) => (new Date(a) > new Date(b) ? a : b)) : null;
  const refresh = connections?.refresh;
  const refreshLine =
    list.length > 0 ? (
      <RefreshLine
        refreshedAt={refreshedAt}
        running={refresh?.state === "running"}
        reading={refresh?.state === "running" ? refresh.institution : null}
        step={refresh?.state === "running" ? (refresh.step ?? null) : null}
        toFix={list.filter((connection) => connection.attention.length > 0).length}
        onRefresh={() => act(refreshConnections())}
        onFix={() => go("settings", "connections")}
      />
    ) : undefined;

  let view = null;
  if (!isBuilt(place.section, place.view)) {
    view = <NotBuilt />;
  } else if (shown === "assets/accounts" && accounts) {
    view = (
      <AccountsScreen
        accounts={accounts}
        chosenId={chosenId}
        detail={detail}
        months={accountMonths}
        onChoose={setChosenId}
        onOpenRegister={(id) => {
          setRegisterAt({ ...registerAt, id, page: 1, show: "all", vendor: null });
          go("cash-flow", "register");
        }}
        onOpenHoldings={() => go("investments", "holdings")}
        onConnect={() => go("settings", "connections")}
      />
    );
  } else if (shown === "assets/net-worth" && netWorth) {
    view = <NetWorthScreen netWorth={netWorth} />;
  } else if (shown === "assets/debts" && debts) {
    view = <DebtsScreen debts={debts} />;
  } else if (shown === "overview/overview" && overview) {
    view = (
      <OverviewScreen
        overview={overview}
        groups={categoryChoices?.groups}
        onReach={ruleReach}
        onSave={(id, categoryId, everyTime) => {
          setProblem(null);
          setTransactionCategory(id, categoryId, everyTime).then(changed, failed);
        }}
        onOpenGroup={(id) => {
          setByPick({ kind: "group", id });
          go("cash-flow", "by-category");
        }}
      />
    );
  } else if (shown === "cash-flow/year-grid" && yearGrid) {
    view = <YearGridScreen grid={yearGrid} />;
  } else if (shown === "cash-flow/calendar" && calendar) {
    view = <CalendarScreen month={calendar} />;
  } else if (shown === "cash-flow/by-category" && pick?.kind === "income" && income) {
    view = <ByCategoryIncome income={income} />;
  } else if (shown === "cash-flow/by-category" && pick?.kind !== "income" && byCategory) {
    view = <ByCategoryScreen data={byCategory} />;
  } else if (shown === "cash-flow/register" && accounts) {
    view = (
      <TransactionsScreen
        accounts={accounts}
        page={registerPage}
        onChoose={(id) => setRegisterAt({ ...registerAt, id, page: 1 })}
        onPage={(page) => setRegisterAt({ ...registerAt, page })}
        groups={categoryChoices?.groups}
        chosenId={registerRow}
        onChooseRow={setRegisterRow}
        onReach={ruleReach}
        onSave={(id, categoryId, everyTime) => {
          setProblem(null);
          setTransactionCategory(id, categoryId, everyTime).then(changed, failed);
        }}
        onVendor={getVendorHistory}
        onShowVendor={(vendor) => setRegisterAt({ ...registerAt, id: null, page: 1, show: "all", vendor })}
        narrow={registerAt.narrow}
        onNarrow={(narrow) => setRegisterAt({ ...registerAt, narrow, page: 1 })}
      />
    );
  } else if (shown === "cash-flow/recurring" && recurring) {
    view = (
      <RecurringScreen
        recurring={recurring}
        onMark={(vendor, decision) => {
          setProblem(null);
          markVendor(vendor, decision).then(changed, failed);
        }}
      />
    );
  } else if (shown === "settings/categories" && categoryChoices) {
    // A refused change is shown by the screen beside the form that sent it.
    view = (
      <CategoriesScreen
        choices={categoryChoices}
        onAddGroup={(name, countsAs) => addGroup(name, countsAs).then(changed)}
        onChangeGroup={(id, change) => changeGroup(id, change).then(changed)}
        onAddCategory={(groupId, name) => addCategory(groupId, name).then(changed)}
        onRenameCategory={(id, name) => renameCategory(id, name).then(changed)}
        onSetCategorySettings={(id, settings) => setCategorySettings(id, settings).then(changed)}
        onRemoveRule={(id) => removeVendorRule(id).then(changed)}
        onMatchLabel={(label, categoryId) => matchBankLabel(label, categoryId).then(changed)}
      />
    );
  } else if (shown === "investments/holdings" && holdings) {
    view = (
      <HoldingsScreen
        holdings={holdings}
        openedId={openedId}
        opened={opened}
        onOpen={(id) => setHoldingsAt({ ...holdingsAt, openedId: id })}
      />
    );
  } else if (shown === "investments/performance" && performance) {
    view = <PerformanceScreen performance={performance} />;
  } else if (shown === "investments/trades" && trades) {
    view = <TradesScreen trades={trades} narrow={tradesAt.narrow} onNarrow={narrowTrades} />;
  } else if (shown === "settings/connections" && connections) {
    view = (
      <ConnectionsScreen
        state={connections}
        takenOver={takenOver}
        onTakeOver={() => {
          setProblem(null);
          takeOverConnections().then(({ taken, refused, ...next }) => {
            setTakenOver({ taken, refused });
            setConnections(next);
          }, failed);
        }}
        onConnect={() => act(connectInstitution())}
        onRenew={(id) => act(renewConnection(id))}
      />
    );
  } else if (shown === "settings/account-kinds" && accounts) {
    view = (
      <AccountKindsScreen
        accounts={accounts}
        funds={funds ?? []}
        onSetFundKind={(securityId, choice) => {
          setProblem(null);
          setFundKind(securityId, choice).then(changed, failed);
        }}
        onSetKind={(id, kind: AccountKind | null) => {
          setProblem(null);
          setAccountKind(id, kind).then(loadAccounts, failed);
        }}
        onSetType={(id, type: InvestmentType | null) => {
          setProblem(null);
          setInvestmentType(id, type).then(() => {
            void loadAccounts();
            changed();
          }, failed);
        }}
      />
    );
  } else if (shown === "settings/assumptions" && taxRates) {
    // A refused rate is shown by the screen beside its fields.
    view = (
      <AssumptionsScreen
        rates={taxRates}
        assumptions={assumptions ?? undefined}
        onSave={(rates) => setTaxRates(rates).then(changed)}
        onSaveAssumptions={(values) => setAssumptions(values).then(changed)}
        onDefaults={() => Promise.all([setTaxRates("defaults"), setAssumptions("defaults")]).then(changed)}
      />
    );
  } else if (shown === "settings/real-estate" && properties) {
    // A refused property is shown by the screen beside its fields.
    view = (
      <RealEstateScreen
        properties={properties}
        onAdd={(fields) => addProperty(fields).then(changed)}
        onChange={(id, fields) => changeProperty(id, fields).then(changed)}
        onRemove={(id) => removeProperty(id).then(changed)}
      />
    );
  } else if (shown === "settings/history" && history) {
    // A refused file is shown by the screen, in place of the last import's message.
    view = (
      <HistoryScreen
        history={history}
        onImport={(file) =>
          importStatement(file).then((result) => {
            changed();
            return result;
          })
        }
        onRemove={(id) => removeImport(id).then(changed)}
      />
    );
  } else if (shown === "projections/monthly" && monthly) {
    view = <MonthlyScreen monthly={monthly} />;
  } else if (shown === "projections/long-term" && longTerm) {
    view = <LongTermScreen longTerm={longTerm} onOpenAssumptions={() => go("settings", "assumptions")} />;
  } else if (shown === "settings/status") {
    view = <StatusScreen status={status} />;
  }

  let controls = undefined;
  if (shown === "overview/overview") {
    controls = <PeriodChoice value={period} onChange={setPeriod} />;
  } else if (shown === "cash-flow/calendar" && calendar) {
    controls = <CalendarStepper month={calendar} onChoose={setCalendarAt} />;
  } else if (shown === "cash-flow/by-category" && categoryChoices && pick) {
    controls = <ByCategoryChoice groups={categoryChoices.groups} value={pick} onChange={setByPick} />;
  } else if (shown === "assets/net-worth") {
    controls = <NetWorthChoice value={netWorthPeriod} onChange={setNetWorthPeriod} />;
  } else if (shown === "investments/holdings") {
    controls = (
      <HoldingsChoice
        accounts={holdingsAt.accounts}
        by={holdingsAt.by}
        onAccounts={(accounts) => setHoldingsAt({ ...holdingsAt, accounts })}
        onBy={(by) => setHoldingsAt({ ...holdingsAt, by, openedId: null })}
      />
    );
  } else if (shown === "investments/performance") {
    controls = (
      <PerformanceChoice
        performance={performance}
        period={performanceAt.period}
        accounts={performanceAt.accounts}
        onPeriod={(period) => setPerformanceAt({ ...performanceAt, period })}
        onAccounts={(accounts) => setPerformanceAt({ ...performanceAt, accounts })}
      />
    );
  } else if (shown === "investments/trades") {
    controls = (
      <TradesChoice
        trades={trades}
        accounts={tradesAt.accounts}
        term={tradesAt.term}
        sold={tradesAt.sold}
        onAccounts={(accounts) => setTradesAt({ ...tradesAt, accounts })}
        onTerm={(term) => setTradesAt({ ...tradesAt, term })}
        onSold={(sold) => setTradesAt({ ...tradesAt, sold })}
        narrow={tradesAt.narrow}
        onNarrow={narrowTrades}
      />
    );
  } else if (shown === "cash-flow/register" && accounts && accounts.length > 0) {
    controls = (
      <>
        <RegisterFilters
          show={registerAt.show}
          toSort={registerPage?.to_sort ?? 0}
          onShow={(show) => setRegisterAt({ ...registerAt, show, page: 1 })}
        />
        {registerAt.vendor !== null && (
          <RegisterVendor
            vendor={registerPage?.vendor ?? registerAt.vendor.key}
            onClear={() => setRegisterAt({ ...registerAt, vendor: null, page: 1 })}
          />
        )}
        <AccountPicker
          accounts={accounts}
          chosenId={registerAt.id}
          onChoose={(id) => setRegisterAt({ ...registerAt, id, page: 1 })}
        />
      </>
    );
  }

  return (
    <div className={styles.page}>
      <AppHeader
        name={status.app}
        profile={status.profile}
        sections={SECTIONS}
        settings={SETTINGS}
        currentSection={place.section}
        currentView={place.view}
        onNavigate={go}
        onLock={onLock}
        status={refreshLine}
        controls={controls}
      />
      <main className={styles.main}>
        {status.backup?.missed && <Notice message={status.backup.missed} />}
        {problem && <Notice message={problem} />}
        {view}
      </main>
    </div>
  );
}
