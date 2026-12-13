// What the app shows while a profile is open: the header with its tabs, the
// refresh line, Settings and Lock, and the view that is chosen. It asks the
// engine for each view's data when the view is opened. When the profile is
// locked, App drops this component and everything it held (requirement 8.13).

import { useCallback, useEffect, useState } from "react";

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
import styles from "./App.module.css";
import { AppHeader, type NavSection } from "./components/AppHeader";
import { Notice } from "./components/Notice";
import { RefreshLine } from "./components/RefreshLine";
import { AccountKindsScreen } from "./screens/AccountKindsScreen";
import { AccountsScreen, type AccountDetail } from "./screens/AccountsScreen";
import { ConnectionsScreen } from "./screens/ConnectionsScreen";
import { HoldingsScreen } from "./screens/HoldingsScreen";
import { StatusScreen } from "./screens/StatusScreen";
import { AccountPicker, TransactionsScreen } from "./screens/TransactionsScreen";

/** How often the connections are asked about while a refresh or a link is under way. */
export const WORK_EVERY_MS = 2000;

// The tabs that have something built (docs/screen-map.md). Overview and
// Projections are shown once their changes build them.
export const SECTIONS: NavSection[] = [
  { id: "spending", label: "Spending", views: [{ id: "register", label: "Register" }] },
  { id: "investments", label: "Investments", views: [{ id: "holdings", label: "Holdings" }] },
  { id: "assets", label: "Assets", views: [{ id: "accounts", label: "Accounts" }] },
];

export const SETTINGS: NavSection = {
  id: "settings",
  label: "Settings",
  views: [
    { id: "connections", label: "Connections" },
    { id: "account-kinds", label: "Account kinds" },
    { id: "status", label: "Status" },
  ],
};

interface Place {
  section: string;
  view: string;
}

const FIRST_PLACE: Place = { section: "assets", view: "accounts" };

function firstView(sectionId: string): string {
  return [...SECTIONS, SETTINGS].find((section) => section.id === sectionId)?.views[0]?.id ?? "";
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
  const [holdings, setHoldings] = useState<HoldingsAccount[] | null>(null);
  const [chosenId, setChosenId] = useState<number | null>(null);
  const [detail, setDetail] = useState<AccountDetail>(null);
  const [registerPage, setRegisterPage] = useState<TransactionPage | null>(null);
  const [registerAt, setRegisterAt] = useState<{ id: number; page: number } | null>(null);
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
    if (accounts && accounts.length > 0 && registerAt === null) setRegisterAt({ id: accounts[0].id, page: 1 });
  }, [accounts, chosenId, registerAt]);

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

  useEffect(() => {
    if (place.section !== "spending" || registerAt === null) return;
    let current = true;
    listTransactions(registerAt.id, registerAt.page).then((page) => current && setRegisterPage(page), failed);
    return () => {
      current = false;
    };
  }, [place.section, registerAt, failed]);

  useEffect(() => {
    if (place.section !== "investments") return;
    let current = true;
    listHoldings().then((found) => current && setHoldings(found), failed);
    return () => {
      current = false;
    };
  }, [place.section, accounts, failed]);

  // While a refresh or a link is under way, keep asking how it is going. When
  // it ends, what the views hold is asked for again.
  const working = busy(connections);
  useEffect(() => {
    if (!working) return;
    const timer = setInterval(() => {
      listConnections().then((next) => {
        setConnections(next);
        if (!busy(next)) void loadAccounts();
      }, failed);
    }, WORK_EVERY_MS);
    return () => clearInterval(timer);
  }, [working, loadAccounts, failed]);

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
  const shown = `${place.section}/${place.view}`;
  if (shown === "assets/accounts" && accounts) {
    view = (
      <AccountsScreen
        accounts={accounts}
        chosenId={chosenId}
        detail={detail}
        onChoose={setChosenId}
        onOpenRegister={(id) => {
          setRegisterAt({ id, page: 1 });
          go("spending", "register");
        }}
        onOpenHoldings={() => go("investments", "holdings")}
        onConnect={() => go("settings", "connections")}
      />
    );
  } else if (shown === "spending/register" && accounts) {
    view = <TransactionsScreen accounts={accounts} page={registerPage} onChoose={(id) => setRegisterAt({ id, page: 1 })} onPage={(page) => registerAt && setRegisterAt({ ...registerAt, page })} />;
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
    shown === "spending/register" && accounts && accounts.length > 0 ? (
      <AccountPicker accounts={accounts} chosenId={registerAt?.id ?? null} onChoose={(id) => setRegisterAt({ id, page: 1 })} />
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
