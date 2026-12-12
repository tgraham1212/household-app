# Profiles

A profile is one complete, separate set of financial data. The app opens one profile at a
time and shows only that profile's data. You might keep one profile for your household and
another for someone else's finances, and the built-in `demo` profile holds invented data for
trying things out.

- **Code:** `engine/household/profiles.py` (list, create, switch),
  `engine/household/storage/__init__.py` (opening a profile's database),
  `engine/household/storage/migrations/001_initial.sql` (the database layout),
  `engine/household/demo.py` (the demo data), `tools/seed_demo.py`
- **Runs:** when the app starts, and from the `household profile` and `household demo`
  commands
- **Tests:** `tests/test_profiles.py`, `tests/test_demo_profile.py`

## Where the data is stored

Each profile is a single database file named after the profile, in
`%APPDATA%\HouseholdApp\profiles\`. The profile `home` is the file `home.db`. Because a
profile is one file, backing it up, moving it to another PC or deleting it is a matter of
copying or deleting that file while the app is closed.

The name of the profile that is open is kept in `%APPDATA%\HouseholdApp\settings.json`, so
the app reopens the same profile next time.

None of this is inside the project folder. See `docs/privacy.md`.

## Commands

Run these from the project folder.

```powershell
uv run household profile list            # list profiles; the open one is marked
uv run household profile create home     # create an empty profile named "home"
uv run household profile open home       # choose which profile the app opens
uv run household demo                    # rebuild the demo profile
```

A profile name is 1 to 40 characters: letters, digits, hyphen and underscore. Other
characters are refused because the name becomes a file name. Names differing only in
capital letters count as the same profile.

If the app is running when you switch profiles, refresh the screen to see the change.

## The demo profile

The demo profile is invented data: three accounts (checking, savings and a credit card) with
18 months of pay, rent, bills, subscriptions, groceries and card payments. It is produced by
a generator from a seed number, and the same seed always produces exactly the same data, so
tests and screenshots stay stable. Its last transaction is dated 30 November 2026 regardless
of when it is built.

The first time the app starts with no profiles, it builds the demo profile and opens it.

All development, tests and screenshots use the demo profile. Real data is never needed to
work on the app.

## How the database layout changes over time

The layout of a profile's database (its tables and columns) is defined by numbered files in
`engine/household/storage/migrations/`. Each profile records which number it has reached.
When the app opens a profile made by an older version, it applies the newer files in order,
so old profiles are brought up to date without losing data. A change that needs new tables
adds the next numbered file; existing files are never edited.

## How amounts are stored

Every amount is a whole number of minor units (cents) with a currency code. See Calc 1 in
`docs/calculations.md`.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. The commands shown must run exactly as written.
