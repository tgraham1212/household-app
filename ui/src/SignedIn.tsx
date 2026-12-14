// What the app shows while a profile is open: the header with its tabs, the
// refresh line, Settings and Lock, and the view that is chosen. Every section
// and view comes from the one table in menu.ts; a view not built yet says so
// (requirement 7.19). This component keeps only what spans views: accounts,
// connections and the refresh line. Each view asks the engine for its own data
// through useEngine, and asks again when a refresh ends. When the profile is
// locked, App drops this component and everything it held (requirement 8.13).

import { useCallback, useEffect, useRef, useState } from "react";

import {
  connectInstitution,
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
  type Connections,
  type HoldingsAccount,
  type Status,
  type TakenOver,
  type TransactionPage,
} from "./api/client";
import { useEngine } from "./api/useEngine";
import styles from "./App.module.css";
import { AppHeader } from "./components/AppHeader";
import { NotBuilt } from "./components/NotBuilt";
import { Notice } from "./components/Notice";
import { RefreshLine } from "./components/RefreshLine";
import { AccountKindsScreen } from "./screens/AccountKindsScreen";
import { AccountsScreen, type AccountDetail } from "./screens/AccountsScreen";
import { ConnectionsScreen } from "./screens/ConnectionsScreen";
import { HoldingsScreen } from "./screens/HoldingsScreen";
import { StatusScreen } from "./screens/StatusScreen";
import { AccountPicker, TransactionsScreen } from "./screens/TransactionsScreen";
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
  // The Register opens on all accounts together; a null id is all of them.
  const [registerAt, setRegisterAt] = useState<{ id: number | null; page: number }>({ id: null, page: 1 });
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
  const registerPage = useEngine<TransactionPage>(
    shown === "cash-flow/register" ? () => listTransactions(registerAt.id, registerAt.page) : null,
    [registerAt.id, registerAt.page, refreshed],
    failed,
  );
  const holdings = useEngine<HoldingsAccount[]>(
    shown === "investments/holdings" ? listHoldings : null,
    [refreshed],
    failed,
  );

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
          setRegisterAt({ id, page: 1 });
          go("cash-flow", "register");
        }}
        onOpenHoldings={() => go("investments", "holdings")}
        onConnect={() => go("settings", "connections")}
      />
    );
  } else if (shown === "cash-flow/register" && accounts) {
    view = <TransactionsScreen accounts={accounts} page={registerPage} onChoose={(id) => setRegisterAt({ id, page: 1 })} onPage={(page) => setRegisterAt({ ...registerAt, page })} />;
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

  const controls =
    shown === "cash-flow/register" && accounts && accounts.length > 0 ? (
      <AccountPicker accounts={accounts} chosenId={registerAt.id} onChoose={(id) => setRegisterAt({ id, page: 1 })} />
    ) : undefined;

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
