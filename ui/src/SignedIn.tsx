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
  getIncome,
  getOverview,
  getRecurring,
  getYearGrid,
  markVendor,
  matchBankLabel,
  removeVendorRule,
  renameCategory,
  ruleReach,
  setTransactionCategory,
  listAccounts,
  listConnections,
  listHoldings,
  listTransactions,
  Refusal,
  refreshConnections,
  renewConnection,
  setAccountKind,
  takeOverConnections,
  type Account,
  type AccountKind,
  type ByCategory,
  type CalendarMonth,
  type Categories,
  type Connections,
  type Income,
  type Overview,
  type Recurring,
  type Show,
  type HoldingsAccount,
  type Status,
  type TakenOver,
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
import { ByCategoryChoice, ByCategoryScreen, type ByCategoryPick } from "./screens/ByCategoryScreen";
import { CalendarScreen, CalendarStepper } from "./screens/CalendarScreen";
import { CategoriesScreen } from "./screens/CategoriesScreen";
import { type ShowAs, TableOrCharts } from "./screens/cashFlowParts";
import { IncomeScreen } from "./screens/IncomeScreen";
import { OverviewScreen } from "./screens/OverviewScreen";
import { RecurringScreen } from "./screens/RecurringScreen";
import { YearGridScreen } from "./screens/YearGridScreen";
import { AccountsScreen, type AccountDetail } from "./screens/AccountsScreen";
import { ConnectionsScreen } from "./screens/ConnectionsScreen";
import { HoldingsScreen } from "./screens/HoldingsScreen";
import { StatusScreen } from "./screens/StatusScreen";
import { AccountPicker, RegisterFilters, TransactionsScreen } from "./screens/TransactionsScreen";
import { FIRST_PLACE, firstView, isBuilt, SECTIONS, SETTINGS } from "./menu";

/** How often the connections are asked about while a refresh or a link is under way. */
export const WORK_EVERY_MS = 2000;

interface Place {
  section: string;
  view: string;
}

function busy(state: Connections | null): boolean {
  return state !== null && (state.refresh.state === "running" || state.linking.state === "waiting");
}

export interface SignedInProps {
  status: Status;
  onLock: () => void;
}

export function SignedIn({ status, onLock }: SignedInProps) {
  const [place, setPlace] = useState<Place>(FIRST_PLACE);
  const [problem, setProblem] = useState<string | null>(null);
  const [accounts, setAccounts] = useState<Account[] | null>(null);
  const [connections, setConnections] = useState<Connections | null>(null);
  const [chosenId, setChosenId] = useState<number | null>(null);
  const [detail, setDetail] = useState<AccountDetail>(null);
  // Counts the refreshes that have ended, so that open views ask again.
  const [refreshed, setRefreshed] = useState(0);
  // Counts the owner's own changes (categories, marks), so that open views ask again.
  const [changes, setChanges] = useState(0);
  // The Overview opens on the month to date (requirement 11.23).
  const [period, setPeriod] = useState<Period>("MTD");
  // The Register opens on all accounts together; a null id is all of them.
  const [registerAt, setRegisterAt] = useState<{ id: number | null; page: number; show: Show }>({
    id: null,
    page: 1,
    show: "all",
  });
  const [registerRow, setRegisterRow] = useState<number | null>(null);
  // Cash flow's own choices: table or charts, the calendar's month (none is this
  // month), and By category's group or category (none is the first spending group).
  const [showAs, setShowAs] = useState<ShowAs>("table");
  const [calendarAt, setCalendarAt] = useState<string | null>(null);
  const [byPick, setByPick] = useState<ByCategoryPick | null>(null);
  const [takenOver, setTakenOver] = useState<Pick<TakenOver, "taken" | "refused"> | null>(null);

  // A refusal is shown in the engine's own words; anything else means the engine did not answer.
  const failed = useCallback((error: unknown) => {
    setProblem(error instanceof Refusal ? error.message : "The engine did not answer. Try again.");
  }, []);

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
    shown === "cash-flow/register" ? () => listTransactions(registerAt.id, registerAt.page, registerAt.show) : null,
    [registerAt.id, registerAt.page, registerAt.show, asked],
    failed,
  );
  const holdings = useEngine<HoldingsAccount[]>(
    shown === "investments/holdings" ? listHoldings : null,
    [refreshed],
    failed,
  );
  const overview = useEngine<Overview>(
    shown === "overview/overview" ? () => getOverview(period) : null,
    [period, asked],
    failed,
  );
  const income = useEngine<Income>(shown === "cash-flow/income" ? getIncome : null, [asked], failed);
  const recurring = useEngine<Recurring>(shown === "cash-flow/recurring" ? getRecurring : null, [asked], failed);
  const categoryChoices = useEngine<Categories>(
    shown === "settings/categories" || shown === "cash-flow/register" || shown === "cash-flow/by-category"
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
  const byCategory = useEngine<ByCategory>(
    shown === "cash-flow/by-category" && pick ? () => getByCategory(pick) : null,
    [pick?.kind, pick?.id, asked],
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
    setPlace({ section, view: view ?? firstView(section) });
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
        onChoose={setChosenId}
        onOpenRegister={(id) => {
          setRegisterAt({ id, page: 1, show: "all" });
          go("cash-flow", "register");
        }}
        onOpenHoldings={() => go("investments", "holdings")}
        onConnect={() => go("settings", "connections")}
      />
    );
  } else if (shown === "overview/overview" && overview) {
    view = (
      <OverviewScreen
        overview={overview}
        onOpenGroup={(id) => {
          setByPick({ kind: "group", id });
          go("cash-flow", "by-category");
        }}
      />
    );
  } else if (shown === "cash-flow/year-grid" && yearGrid) {
    view = <YearGridScreen grid={yearGrid} show={showAs} />;
  } else if (shown === "cash-flow/calendar" && calendar) {
    view = <CalendarScreen month={calendar} />;
  } else if (shown === "cash-flow/by-category" && byCategory) {
    view = <ByCategoryScreen data={byCategory} show={showAs} />;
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
      />
    );
  } else if (shown === "cash-flow/income" && income) {
    view = <IncomeScreen income={income} show={showAs} />;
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
        onRemoveRule={(id) => removeVendorRule(id).then(changed)}
        onMatchLabel={(label, categoryId) => matchBankLabel(label, categoryId).then(changed)}
      />
    );
  } else if (shown === "investments/holdings" && holdings) {
    view = <HoldingsScreen accounts={holdings} />;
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
        onSetKind={(id, kind: AccountKind | null) => {
          setProblem(null);
          setAccountKind(id, kind).then(loadAccounts, failed);
        }}
      />
    );
  } else if (shown === "settings/status") {
    view = <StatusScreen status={status} />;
  }

  let controls = undefined;
  const tableOrCharts = <TableOrCharts value={showAs} onChange={setShowAs} />;
  if (shown === "overview/overview") {
    controls = <PeriodChoice value={period} onChange={setPeriod} />;
  } else if (shown === "cash-flow/year-grid" || shown === "cash-flow/income") {
    controls = tableOrCharts;
  } else if (shown === "cash-flow/calendar" && calendar) {
    controls = <CalendarStepper month={calendar} onChoose={setCalendarAt} />;
  } else if (shown === "cash-flow/by-category" && categoryChoices && pick) {
    controls = (
      <>
        <ByCategoryChoice groups={categoryChoices.groups} value={pick} onChange={setByPick} />
        {tableOrCharts}
      </>
    );
  } else if (shown === "cash-flow/register" && accounts && accounts.length > 0) {
    controls = (
      <>
        <RegisterFilters
          show={registerAt.show}
          toSort={registerPage?.to_sort ?? 0}
          onShow={(show) => setRegisterAt({ ...registerAt, show, page: 1 })}
        />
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
