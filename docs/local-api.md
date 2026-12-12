# The Local API

The app has two halves: the **engine**, which holds the data and does the calculations, and
the **screen**, which shows them. The screen asks the engine for everything through the
local API described here. Nothing else on the screen fetches data, which is what will let
the screen run in its own window later without being rewritten (requirement 5.5).

- **Code:** `engine/household/api/__init__.py` (the requests), `engine/household/api/session.py`
  (the session key and the rules sent with every answer), `engine/household/launcher.py`
  (starting the engine), `ui/src/api/client.ts` (the screen's one data client)
- **Runs:** whenever the app is running, on 127.0.0.1. Started with `uv run household` the
  port is 8321; started by the window program it is a free port chosen at that start.
- **Tests:** `tests/test_app_shell.py`, `tests/test_privacy.py`, `ui/src/App.test.tsx`

## Who can reach it

Only this PC. The engine listens on the loopback address 127.0.0.1 and refuses to start on
any other address (requirement 5.1), so other devices on your home network and the internet
cannot connect. It also refuses requests that are addressed to any name other than
`127.0.0.1` or `localhost`, which stops a web page from reaching it under a disguised name.

Being on this PC is not enough either. The engine answers only the one window or browser tab
it was started for, which proves itself with a key (next section).

## The session key

Other programs on the PC, and pages open in a browser, can all send requests to 127.0.0.1.
So that none of them gets figures from the engine, every start of the engine has a key
(requirements 5.8 and 5.9):

1. Whoever starts the engine has a **start-up key**: 32 random bytes. The window program
   makes one and hands it to the engine through the setting `HOUSEHOLD_START_KEY`; with
   `uv run household` the engine makes its own.
2. The window (or the browser tab that `uv run household` opens) first loads
   `/enter?key=...`. If the key is right and has not been used, the engine makes a second
   random value, the **session key**, hands it over as a cookie, and sends the window on to
   the screen. The start-up key is now used up; presenting it again is refused.
3. Every later request carries the cookie automatically. A request without it gets code 401
   and one sentence saying the address answers only the window it was started for. That
   applies to the screen's own files as well as to `/api/`.

The cookie is marked so that page scripts cannot read it (`HttpOnly`) and so that it goes
only with requests made from the engine's own pages (`SameSite=Strict`). It has no expiry
date and each start makes new keys, so nothing from one start works on the next. The
screen's code knows nothing about any of this.

`uv run household --no-browser` prints the `/enter` address instead of opening it. Open it
once and that browser is the engine's session.

**A limit of the browser route:** browsers share a cookie between every port on one host, so
a browser that has entered also sends the session cookie to any other program serving pages
on 127.0.0.1 on this PC. Those are your own programs, and the window is not affected,
because it never visits another address. It is also what lets the screen's development
server (below) work.

## Rules sent with every answer

| Rule | What it does | Requirement |
|---|---|---|
| `Cache-Control: no-store` on every answer under `/api/`, on `/enter` and on every refusal | A browser, and the window's browser part, keeps a cache on disk. This keeps figures out of it. The screen's own files may be cached; they hold no data. | 2.8 |
| A content security policy on every answer | Tells the browser part that a page may load scripts, styles, fonts and images from the engine only, and may contact the engine only. No address is named in it. Scripts written into a page are refused; style attributes are allowed, because the screen sets sizes that way. | 5.10 |

## Every request the engine accepts

| Method | Path | Changes data | What it does |
|---|---|---|---|
| GET | `/enter` | no | Exchanges the start-up key for the session key, once, and sends the caller on to the screen. |
| GET | `/api/status` | no | Reports the app name, the version and the name of the open profile. |
| GET | `/api/profiles` | no | Lists the profiles and says which one is open. |
| POST | `/api/profiles` | yes | Creates an empty profile from a name. |
| PUT | `/api/profiles/open` | yes | Makes the named profile the open one. |

`tests/test_app_shell.py::test_changing_routes_are_local_only` compares this table with the
engine's own description of itself. It fails if a request is added without being listed
here, if the "Changes data" column is wrong, or if a request that changes data touches
anything other than the owner's local records: profiles, categories and settings
(requirement 5.3). No request reaches a financial account. See `docs/read-only.md`.

## When a request is refused

A refused request comes back with a short message in plain language and one of these codes:

| Code | Meaning |
|---|---|
| 400 | The profile name uses characters that are not allowed, or the request was addressed to a name other than this PC's. |
| 401 | The request did not carry the session key, or `/enter` was given a wrong or used-up key. |
| 404 | There is no profile with that name. |
| 409 | A profile with that name already exists. |

## How the screen is served

For normal use the screen is built once (`npm --prefix ui run build`) and the engine serves
the built files itself, so starting the engine is all it takes to use the app. During
development the screen can instead run on its own local server with instant reloading
(`npm --prefix ui run dev`), which forwards `/api` requests to the engine. Start the engine
with `uv run household --no-browser`, open the `/enter` address it prints once in the same
browser, and the development server's requests then carry the session key.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. Every request the engine accepts must appear in the table, in the same row format,
because a test reads the table.
