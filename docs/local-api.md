# The Local API

The app has two halves: the **engine**, which holds the data and does the calculations, and
the **screen**, which shows them. The screen asks the engine for everything through the
local API described here. Nothing else on the screen fetches data, which is what will let
the screen run in its own window later without being rewritten (requirement 5.5).

- **Code:** `engine/household/api/__init__.py` (the requests), `engine/household/launcher.py`
  (starting the engine), `ui/src/api/client.ts` (the screen's one data client)
- **Runs:** whenever the app is running, at `http://127.0.0.1:8321/`
- **Tests:** `tests/test_app_shell.py`, `ui/src/App.test.tsx`

## Who can reach it

Only this PC. The engine listens on the loopback address 127.0.0.1 and refuses to start on
any other address (requirement 5.1), so other devices on your home network and the internet
cannot connect. It also refuses requests that are addressed to any name other than
`127.0.0.1` or `localhost`, which stops a web page from reaching it under a disguised name.

## Every request the engine accepts

| Method | Path | Changes data | What it does |
|---|---|---|---|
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
| 400 | The profile name uses characters that are not allowed. |
| 404 | There is no profile with that name. |
| 409 | A profile with that name already exists. |

## How the screen is served

For normal use the screen is built once (`npm --prefix ui run build`) and the engine serves
the built files itself, so starting the engine is all it takes to use the app. During
development the screen can instead run on its own local server with instant reloading
(`npm --prefix ui run dev`), which forwards `/api` requests to the engine.

## Keeping This Document Current

Update this document in the same change as any edit to the files listed under **Code**
above. Every request the engine accepts must appear in the table, in the same row format,
because a test reads the table.
