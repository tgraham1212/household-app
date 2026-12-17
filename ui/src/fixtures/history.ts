// Invented sample answers for Settings › History and an import of a bank's file. The figures
// follow round 8's option C, revised: four of the demo profile's bank and card accounts on a
// scale from June 2024 to December 2026, one of them filled in by an import. They are made up
// so the screen can be built and drawn before the engine answers; they are not the engine's.

import type { History, ImportResult } from "../api/client";

/** Rewards Card had about 2 months from Plaid, and an import added the 22 months before. */
export const history: History = {
  from_month: "2024-06",
  to_month: "2026-12",
  accounts: [
    {
      id: 1,
      name: "Everyday Checking",
      institution: "Lakeshore Bank",
      mask: "4410",
      kind: "checking",
      plaid_from: "2024-12-17",
      plaid_to: "2026-12-13",
      imports: [],
      begins_on: "2024-12-17",
    },
    {
      id: 2,
      name: "Rainy Day Savings",
      institution: "Lakeshore Bank",
      mask: "4428",
      kind: "savings",
      plaid_from: "2024-12-17",
      plaid_to: "2026-12-11",
      imports: [],
      begins_on: "2024-12-17",
    },
    {
      id: 3,
      name: "Rewards Card",
      institution: "Summit Card Services",
      mask: "7702",
      kind: "credit_card",
      plaid_from: "2026-10-16",
      plaid_to: "2026-12-12",
      imports: [
        {
          id: 1,
          first_day: "2024-12-18",
          last_day: "2026-10-15",
          transactions: 1284,
          imported_on: "2026-12-17",
        },
      ],
      begins_on: "2024-12-18",
    },
    {
      id: 7,
      name: "Store Card",
      institution: "Pine Credit",
      mask: "3381",
      kind: "credit_card",
      plaid_from: "2024-06-03",
      plaid_to: "2026-12-02",
      imports: [],
      begins_on: "2024-06-03",
    },
  ],
};

/** The same profile before the import: Rewards Card from Plaid only. */
export const historyBeforeImport: History = {
  ...history,
  accounts: history.accounts.map((account) =>
    account.id === 3 ? { ...account, imports: [], begins_on: account.plaid_from } : account,
  ),
};

/** The import of one file holding Rewards Card, whose balance agrees. */
export const importResult: ImportResult = {
  accounts: [
    {
      account_id: 3,
      name: "Rewards Card",
      mask: "7702",
      added: 1284,
      repeats: 0,
      unreadable: 0,
      usual_category: 1031,
      to_sort: 253,
      first_day: "2024-12-18",
      last_day: "2026-10-15",
      balance: { state: "agrees", off_minor: null, on: "2026-12-15" },
    },
  ],
  skipped: [],
};

/** A file whose balance is off by 12.40, with an account that matches none of the owner's. */
export const importResultOff: ImportResult = {
  accounts: [{ ...importResult.accounts[0], balance: { state: "off", off_minor: 1240, on: "2026-12-15" } }],
  skipped: [{ mask: "7731", reason: "none", matches: 0 }],
};

/** The same file imported again: nothing added, every transaction a repeat. */
export const importResultRepeat: ImportResult = {
  accounts: [
    {
      ...importResult.accounts[0],
      added: 0,
      repeats: 1284,
      usual_category: 0,
      to_sort: 0,
      first_day: null,
      last_day: null,
    },
  ],
  skipped: [],
};
