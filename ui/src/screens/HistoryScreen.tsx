// Settings › History (requirement 10.25; docs/statement-import.md): import a bank's OFX file,
// see what the last import did, and each bank and card account's history from Plaid and from
// imports, with a way to remove each import. Piece D builds it out.

import type { History, ImportResult } from "../api/client";
import { Panel } from "../components/Panel";

export interface HistoryScreenProps {
  history: History;
  /** Import the file the owner chose. A refusal rejects with the engine's own words. */
  onImport: (file: Blob) => Promise<ImportResult>;
  /** Remove an import and its transactions. */
  onRemove: (importId: number) => Promise<void>;
}

export function HistoryScreen({ history }: HistoryScreenProps) {
  return <Panel title="History by account">{history.accounts.length === 0 && <p>No bank or card accounts.</p>}</Panel>;
}
