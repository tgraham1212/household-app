# The Screen Map

This page shows where every screen of the app sits: which tab, which view, which mock-up
decided its layout, and whether it is built yet. Read it before designing a new screen, and
record the outcome here in the same change.

- **Code:** `ui/src/App.tsx` (the signed-out screens), `ui/src/SignedIn.tsx` (what the header
  offers once a profile is open and which view each choice shows),
  `ui/src/components/AppHeader.tsx` (the header itself), `ui/src/fixtures/sample.ts` (the
  sections the living style guide shows)
- **Mock-ups:** kept privately at claude.ai; only the owner can open these links.
  - The look: https://claude.ai/artifact/4hkoZLdpqVqXhhtSMyruZh (rounds 1 to 5)
  - Sign-in: https://claude.ai/artifact/V7BW5xCvv1WD1mWaRYfx3K (rounds 1 and 2)
  - Accounts: https://claude.ai/artifact/G9nCKfhAgwM9SnkkQXRUso (rounds 1 to 3)

## Placing a new screen

1. Find its tab and view below. Data the owner reads often goes in a tab. Setup, which is
   done once or rarely (connecting an institution, choosing an account's kind), goes in
   Settings.
2. Draw the mock-ups inside the chosen header, as it appears in "The header" below.
3. When the owner chooses, record here the tab, the view, the mock-up and the date.

## The header

The header has five tabs, with the current tab's views underneath (Menu B, chosen in round 4
of the look mock-ups on 2026-12-12; the app icon in round 5). Its right side shows the refresh
line, the open profile, "read-only", and the Settings and Lock buttons (requirement 7.10).
Tabs with nothing built yet are hidden, and the app opens on Assets.

| Part | Decided in | State |
|---|---|---|
| Five tabs, views under the current one | Look, rounds 4 and 5, 2026-12-12 | Built (`AppHeader`); Spending, Investments and Assets shown by connected-accounts |
| Refresh line on the right: when the data was last refreshed, a Refresh button, and a mark when a connection needs attention | Accounts, round 2, 2026-12-13 | Built by connected-accounts (`RefreshLine`) |
| Settings and Lock as two icon buttons side by side: a gear and a padlock, drawn like the app icon | Accounts, round 2, 2026-12-13 (beside Lock, as icons); icons in round 3, set B (a solid gear with a round hole; a padlock with the roof's round-ended shackle and the door's square keyhole), 2026-12-13 | Built by connected-accounts (`HeaderIcons`, `IconButton`) |

## Tabs and views

| Tab | View | What it shows | Decided in | State |
|---|---|---|---|---|
| Overview | Dashboard | The month at a glance: net worth, spending against a usual month | Look, round 3 | Planned |
| Overview | Statement | The month as a statement: money in, money out, what was left | Look, round 3 | Planned |
| Spending | Year grid | Spending by category and month | Look, round 3 | Planned |
| Spending | Calendar | Spending by day | Look, round 3 | Planned |
| Spending | Category charts | One small chart for each category | Look, round 3 | Planned |
| Spending | By category | One category's months and transactions | Look, round 3 | Planned |
| Spending | Register | Every transaction, newest first, for all accounts or one | Look, round 3; accounts, round 2, 2026-12-13 | Built by connected-accounts for one account at a time; all accounts together is not built yet |
| Investments | Holdings | Each investment account's positions | Accounts, round 2, 2026-12-13 | Built by connected-accounts |
| Assets | Accounts | Every account by kind with its balance; the chosen account's latest transactions or positions beside it | Accounts, round 2 (layout B of round 1), 2026-12-13 | Built by connected-accounts |
| Projections | (none yet) | Where net worth is heading | Not drawn | Planned |

## Settings

Settings is not a tab. It is reached from the gear on the right side of the header and has
its own views.

| View | What it shows | Decided in | State |
|---|---|---|---|
| Connections | Each connected institution, its last refresh and what needs attention; connecting a new one | Accounts, round 2, 2026-12-13 | Built by connected-accounts |
| Account kinds | Each account's kind, as the institution reports it or as the owner sets it | Accounts, round 2, 2026-12-13 | Built by connected-accounts |
| Status | The app's version, the open profile and the newest backup | Accounts, round 2, 2026-12-13 | Moved here by connected-accounts |

## Screens without the header

The screens shown while no profile is open stand on a plate in the middle of the window,
with the app icon and name above their fields (requirement 7.17).

| Screen | Decided in | State |
|---|---|---|
| Sign in, Locked, New profile, Recovery key, Reset password | Sign-in, round 2, 2026-12-13 | Built by profile-protection |

## Set aside

| What | Why | When |
|---|---|---|
| Accounts, round 1: Accounts, Connections and Status as tabs of their own | It added three tabs beside the five already chosen, and put setup in the tabs | 2026-12-13 |

## Keeping This Document Current

Update this page in the same change as any edit to the files listed under **Code** above, and
whenever the owner chooses or sets aside a mock-up.
