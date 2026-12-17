// Settings › History (requirement 10.25; docs/statement-import.md): import a bank's OFX file,
// see what the last import did, and each bank and card account's history from Plaid and from
// imports, with a way to remove each import after one question. The last import's message is
// kept in this screen only, and is gone when the owner leaves it.

import { useRef, useState } from "react";

import {
  Refusal,
  type History,
  type HistoryAccount,
  type HistoryImport,
  type ImportedAccount,
  type ImportResult,
} from "../api/client";
import { HistoryBar } from "../charts/HistoryBar";
import { Button } from "../components/Button";
import { Notice } from "../components/Notice";
import { Panel } from "../components/Panel";
import { formatDay } from "../format/dates";
import { formatMoney } from "../format/money";
import own from "./HistoryScreen.module.css";
import views from "./views.module.css";

export interface HistoryScreenProps {
  history: History;
  /** Import the file the owner chose. A refusal rejects with the engine's own words. */
  onImport: (file: Blob) => Promise<ImportResult>;
  /** Remove an import and its transactions. */
  onRemove: (importId: number) => Promise<void>;
}

const NO_ANSWER = "The engine did not answer. Try again.";
const CURRENCY = "USD";

const counted = (count: number, one: string, many: string) => `${count.toLocaleString("en-US")} ${count === 1 ? one : many}`;
const nameOf = (account: { name: string; mask: string }) => `${account.name} ...${account.mask}`;
const daysOf = (first: string, last: string) => `${formatDay(first)} to ${formatDay(last)}`;

interface Line {
  text: string;
  /** False when something needs the owner's eye: a balance that is off, or a skipped account. */
  good: boolean;
}

/** What one import did to one account, as a sentence. */
function lineFor(done: ImportedAccount): Line {
  const who = nameOf(done);
  const range = done.first_day && done.last_day ? `, ${daysOf(done.first_day, done.last_day)}` : "";
  const parts = [`Imported ${counted(done.added, "transaction", "transactions")} for ${who}${range}.`];
  let good = true;
  if (done.added > 0) {
    parts.push(`${done.usual_category.toLocaleString("en-US")} took their vendor's usual category; ${done.to_sort.toLocaleString("en-US")} are in To sort.`);
  }
  if (done.repeats > 0) {
    parts.push(`${done.repeats.toLocaleString("en-US")} ${done.repeats === 1 ? "was" : "were"} imported before and ${done.repeats === 1 ? "was" : "were"} skipped.`);
  }
  if (done.unreadable > 0) {
    good = false;
    parts.push(`${done.unreadable.toLocaleString("en-US")} had no amount that could be read and ${done.unreadable === 1 ? "was" : "were"} skipped.`);
  }
  const { state, off_minor, on } = done.balance;
  if (state === "off" && off_minor !== null && on) {
    good = false;
    parts.push(`Its balance is off by ${formatMoney(off_minor, CURRENCY)} on ${formatDay(on)}, so a transaction may be missing or doubled.`);
  } else if (state === "unknown") {
    good = false;
    parts.push("The file gave no balance to check against Plaid's.");
  } else if (state === "agrees" && done.added > 0) {
    parts.push("The balance agrees with Plaid's.");
  }
  return { text: parts.join(" "), good };
}

function skippedLine({ mask, reason, matches }: ImportResult["skipped"][number]): Line {
  return {
    good: false,
    text:
      reason === "none"
        ? `The account ending ${mask} matches none of yours and was skipped.`
        : `The account ending ${mask} matches ${matches} of yours, so it was skipped.`,
  };
}

export function HistoryScreen({ history, onImport, onRemove }: HistoryScreenProps) {
  const picker = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<Line[] | null>(null);
  const [refused, setRefused] = useState<string | null>(null);
  const [removing, setRemoving] = useState<number | null>(null);
  const [removeRefused, setRemoveRefused] = useState<string | null>(null);

  const words = (error: unknown) => (error instanceof Refusal ? error.message : NO_ANSWER);

  const importFile = (file: File | undefined) => {
    if (!file) return;
    setBusy(true);
    setMessage(null);
    setRefused(null);
    onImport(file).then(
      (result) => {
        setBusy(false);
        setMessage([...result.accounts.map(lineFor), ...result.skipped.map(skippedLine)]);
      },
      (error: unknown) => {
        setBusy(false);
        setRefused(words(error));
      },
    );
  };

  const remove = (importId: number) => {
    setBusy(true);
    setRemoveRefused(null);
    onRemove(importId).then(
      () => {
        setBusy(false);
        setRemoving(null);
      },
      (error: unknown) => {
        setBusy(false);
        setRemoving(null);
        setRemoveRefused(words(error));
      },
    );
  };

  const asideOf = (account: HistoryAccount) => (
    <>
      <span className={own.begins}>{account.begins_on ? `Since ${formatDay(account.begins_on)}` : "No history yet"}</span>
      {account.imports.map((entry) => (
        <Removal
          key={entry.id}
          account={account}
          entry={entry}
          several={account.imports.length > 1}
          asking={removing === entry.id}
          busy={busy}
          onAsk={() => setRemoving(entry.id)}
          onKeep={() => setRemoving(null)}
          onRemove={() => remove(entry.id)}
        />
      ))}
    </>
  );

  return (
    <div className={views.stack}>
      <Panel title="Import an OFX file">
        <div className={own.import}>
          <input
            ref={picker}
            type="file"
            accept=".ofx,.qfx"
            aria-label="OFX file"
            className={own.file}
            tabIndex={-1}
            onChange={(event) => {
              importFile(event.target.files?.[0]);
              event.target.value = "";
            }}
          />
          <div>
            <Button kind="main" disabled={busy} onClick={() => picker.current?.click()}>
              Import an OFX file
            </Button>
          </div>
          {refused && <Notice message={refused} />}
          {message && (
            <ul className={own.message} aria-label="The last import">
              {message.map((line) => (
                <li key={line.text} className={own.line}>
                  <span className={own.mark} data-good={line.good || undefined}>
                    {line.good ? "ok" : "!"}
                  </span>
                  <span>{line.text}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </Panel>

      <Panel title="History by account">
        {removeRefused && <Notice message={removeRefused} />}
        {history.accounts.length === 0 ? (
          <p className={views.quiet}>No bank or card accounts.</p>
        ) : (
          <HistoryBar
            title="History by account"
            fromMonth={history.from_month}
            toMonth={history.to_month}
            rows={history.accounts.map((account) => ({
              key: String(account.id),
              name: nameOf(account),
              plaidFrom: account.plaid_from,
              plaidTo: account.plaid_to,
              imports: account.imports,
              aside: asideOf(account),
            }))}
          />
        )}
      </Panel>
    </div>
  );
}

function Removal({
  account,
  entry,
  several,
  asking,
  busy,
  onAsk,
  onKeep,
  onRemove,
}: {
  account: HistoryAccount;
  entry: HistoryImport;
  several: boolean;
  asking: boolean;
  busy: boolean;
  onAsk: () => void;
  onKeep: () => void;
  onRemove: () => void;
}) {
  const days = daysOf(entry.first_day, entry.last_day);
  if (asking) {
    return (
      <span className={own.sure}>
        <span>{`Remove the ${account.name} import, ${days}, and its ${counted(entry.transactions, "transaction", "transactions")}?`}</span>
        <Button kind="link" disabled={busy} onClick={onRemove}>
          Remove it
        </Button>
        <Button kind="link" onClick={onKeep}>
          Keep it
        </Button>
      </span>
    );
  }
  return (
    <Button kind="link" disabled={busy} onClick={onAsk}>
      {several ? `Remove the import, ${days}` : "Remove the import"}
    </Button>
  );
}
