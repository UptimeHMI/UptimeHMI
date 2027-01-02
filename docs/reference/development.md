# Development

This page covers the repository layout, local development setup, schema-parity rules, exact file touchpoints for common extensions, and test/lint commands for UptimeHMI.

## Contents

- [Repository layout](#repository-layout)
- [Development setup](#development-setup)
- [Running dev servers](#running-dev-servers)
- [Schema parity rule](#schema-parity-rule)
- [Extension touchpoints](#extension-touchpoints)
- [Adding a widget kind](#adding-a-widget-kind)
- [Adding a project SDK widget](#adding-a-project-sdk-widget)
- [Test and lint commands](#test-and-lint-commands)
- [Demo plant for development](#demo-plant-for-development)
- [Coding conventions and provenance rule](#coding-conventions-and-provenance-rule)
- [Related](#related)

## Repository layout

```text
UptimeHMI/
  contracts/            # layout.json, widget-cards.json and test vectors, read by Python and TypeScript
  backend/
    station/            # The HMI station and projects server
      core/             # Values, tags, expressions, translations, project document
      automation/       # Calculated tags and event scripts
      sequences/        # Sequence program, runner and the client PC host
      runtime/          # One running project: values, sampling, HTTP routes
      server/           # Projects server: sign-in, accounts, workers, routing
      client/           # Desktop launcher, start window, pairing, client data logger
      opc/ historian/ alarms/ storage/ widgets/ reports/ datalog/ sync/ plant_demo/
    simulators/         # Simulated PLCs, a package of its own: one file each in plcs/
    tests/              # pytest; tests/station/ covers the station package, tests/simulators/ the simulated PLCs
  frontend/
    apps/hmi/           # The browser app: shell/ and one folder per feature under features/
    packages/model/     # Project types, parsers and rules. Imports nothing else
    packages/station-client/   # The only code that talks to the server
    packages/screens/   # Widgets, operator screens, trends
    packages/widget-sdk/       # defineWidget and field, for widget authors
    widget-packs/ themes/      # Extensions, found by folder. Packs share widget-packs/_shared
  deploy/               # Docker and the Windows executable
  docs/                 # User guides (guide/) and reference (reference/)
```

`frontend/apps/hmi/test/boundaries.test.ts` fails when a package imports from a layer above it. ESLint fails when a frontend source file passes 500 lines: split it into components or helpers.

## Development setup

Prerequisites: Python `>=3.14`, `uv`, and Node.js `>=24.12`.

Develop and test on Windows, the only supported system for now ([roadmap](../ROADMAP.md)). Run from the repository root in PowerShell:

```powershell
uv sync
pnpm --dir frontend install
pnpm --dir frontend build
```

## Running dev servers

- **Standalone station (port `4178`)**:
  ```powershell
  uv run --no-sync uptimehmi-station
  ```
- **Projects supervisor (port `4188`)**:
  ```powershell
  uv run --no-sync uptimehmi-projects
  ```
- **Frontend Vite dev server** (hot reload during UI work):
  ```powershell
  pnpm --dir frontend dev
  ```
- **Desktop launcher** (server or client mode):
  ```powershell
  uv run --no-sync uptimehmi-app --server
  ```

## Schema parity rule

Every project schema validator and expression/SVG helper in `frontend/packages/model/src/*.ts` is mirrored under `backend/station/`:

| TypeScript (`frontend/packages/model/src/`) | Python (`backend/station/`) |
|---|---|
| `project.ts`, `protocol.ts` | `core/project.py` |
| `layout.json`, `layoutSchema.ts`, `layout/*.ts`, `screens.ts` | `widgets/schema.py` (loads `contracts/layout.json`), `widgets/screens.py` |
| `translations.ts` | `core/translations.py` |
| `opc.ts` | `opc/mapping.py`, `opc/link.py` |
| `modbus.ts` | `opc/modbus.py` |
| `binds.ts` | `widgets/binds.py` |
| `behavior.ts` | `widgets/behavior.py` |
| `alarms.ts` | `alarms/rules.py` |
| `program.ts` | `sequences/program.py` |
| `virtual.ts` | `automation/virtual_tags.py`, `script_rules.py`, `script_engine.py` |
| `expressions.ts` | `core/expressions.py` |
| `reports.ts` | `reports/parse.py` |
| `notify.ts` | `alarms/notify.py` |
| `svg.ts` | `widgets/svg.py` |
| `tags.ts` | `core/tags.py` |
| `widgetCards.ts`, `widget-cards.json` | `widgets/cards.py` (loads `contracts/widget-cards.json`) |

**Adding a field safely**:
1. If the field is a layout limit, enum or extra widget key, add it to `contracts/layout.json`. `pnpm --dir frontend test`, `pnpm --dir frontend lint` and `pnpm --dir frontend build` rewrite `frontend/packages/model/src/layoutSchema.ts` from that file; Python loads the same JSON.
2. Add the field as optional (with a backward-compatible default when omitted) in the TypeScript parser under `frontend/packages/model/src/layout/` and its Python twin under `backend/station/widgets/`.
3. Preserve identical validation rules, limits, and error messages on both sides.
4. Add or update parity test cases in the package's `test/` folder and `backend/tests/station/` (and `contracts/vectors/` if touching expressions or virtual tags).

## Extension touchpoints

### Adding a widget kind

Every built-in kind has a **widget card** in `contracts/widget-cards.json`. TypeScript (`frontend/packages/model/src/widgetCards.ts`) and Python (`backend/station/widgets/cards.py`) both load that file. A card declares `kind`, `title`, default `size`, palette `group`, `description`, tag `bind` rule, inspector `fields`, and whether extra values live in `props` (`packed: true`). A packed card also names a `face`: `chip`, `readout`, `lamp`, `bar` or `button`. The editor palette, default size, simple inspector fields and backend validation all read that card. `kinds` and `KINDS` come from the card list. Do not keep a second hand-written card list in Python.

A field with `bindable: true` may take a live binding: `{ "from": "tag", "tag": "level" }`, `{ "from": "expr", "expr": "level" }` or `{ "from": "role", "role": "operator" }`. The widget `label` is always bindable. The existing `tag` binding stays as it is. Bindings apply in the designer preview and in the operator view.

JSON imports widen `kind` to string, so TypeScript cannot take literal kinds from the catalog alone. `pnpm --dir frontend test`, `pnpm --dir frontend lint`, `pnpm --dir frontend build` and Vite start rewrite `frontend/packages/model/src/widget-kinds.ts` and `frontend/packages/model/src/layoutSchema.ts` from `contracts/widget-cards.json` and `contracts/layout.json`. Python loads the same JSON files. Packaging copies both catalogs beside the widgets package.

To add a simple packed widget:

1. Add one object to `contracts/widget-cards.json`. Set `"packed": true` and a `face`. List extra fields and mark bindable ones. Defaults come from each field `fallback`.
2. The palette, layout parser, packed face and inspector pick the kind up from the card. Add an icon in `frontend/packages/screens/src/widgets/registry.ts` only if you want one; otherwise the palette uses a default icon.
3. Run the card tests. They check that every packed card parses; they do not require Badge to be the only packed kind.

To add a drawn built-in (a custom drawing rather than a packed face):

1. Add one object to `contracts/widget-cards.json`. Leave `"packed": false`. Extra inspector fields, if any, live on the widget and are listed on the card.
2. Add one renderer module under `frontend/packages/screens/src/widgets/drawn/`.
3. Map the kind to that renderer in `frontend/packages/screens/src/widgets/renderers.tsx`. Do not add another branch in `Screens.tsx`.
4. Add an icon in `frontend/packages/screens/src/widgets/registry.ts` only if you want one.

Sight glass, the built-in drawn example, looks like this:

```json
{
  "kind": "sightglass",
  "title": "Sight glass",
  "size": [120, 200],
  "bind": "number",
  "group": "P&ID",
  "description": "Vertical sight glass filled to a tank or line level.",
  "fields": [],
  "packed": false
}
```

A saved Sight glass stores `{ kind: 'sightglass', tag: 'level' }` plus the common box fields.

Badge, the built-in packed example, looks like this:

```json
{
  "kind": "badge",
  "title": "Badge",
  "size": [160, 48],
  "bind": "none",
  "group": "Instruments",
  "description": "Short caption chip. Extra fields live in props.",
  "fields": [
    { "key": "caption", "title": "Caption", "hold": "text", "fallback": "OK", "bindable": true },
    { "key": "tone", "title": "Tone", "hold": "choice", "fallback": "ok", "choices": ["ok", "warn", "alarm"] }
  ],
  "packed": true,
  "face": "chip"
}
```

A saved Badge widget stores `{ kind: 'badge', tag: '', props: { caption: 'OK', tone: 'ok' } }` plus the common box fields.

A second packed example, a fill readout, would use `"face": "readout"` and `"bind": "number"` so the face can show the bound value.

Older built-in kinds that keep a custom renderer still have a card for palette, size, tag rule and simple inspector fields such as fit, format, page target and time window. Diagrams, tables, bar charts, SVG markup, camera URLs, pipe colour and custom plugins keep their own inspector sections for nested data. New drawn kinds use the renderer registry above.

### Adding a project SDK widget

A project author does not add a built-in kind. Install a widget folder with `manifest.json` and one script (`widget.js`, `widget.ts` or `widget.tsx`). The station compiles TypeScript on install. Each installed widget appears in the palette as its own item, and a saved layout stores the plugin id as `kind`. Older layouts with `kind: "custom"` still load. The inspector is generated from the manifest `fields`. The steps, manifest fields and `uptime_hmi` frame API are in [Custom graphics](../guide/custom-graphics.md#project-sdk-widgets).

### Adding an OPC-backed tag type

1. `frontend/packages/model/src/tags.ts`, `frontend/packages/model/src/opc.ts` and `backend/station/core/tags.py`, `backend/station/opc/mapping.py` — update `Tag['type']` and `parseSource()`.
2. `backend/station/opc/values.py` — update `_scalar()` and `to_variant()` for `asyncua` VariantType mapping.
3. `backend/station/core/expressions.py`, `frontend/packages/model/src/expressions.ts`, `backend/station/alarms/rules.py`, `frontend/packages/model/src/alarms.ts` — handle the new type in expressions and alarm conditions.
4. `frontend/apps/hmi/src/features/tags/Control.tsx`, `frontend/packages/screens/src/layout/format.ts`, `frontend/apps/hmi/src/features/opc/Opc.tsx` — render and edit values of the new type.
5. `backend/tests/station/test_opc.py`, `backend/tests/station/test_plc_tags.py`, `frontend/packages/model/test/shared.test.ts`.

### Adding a REST endpoint

1. Station endpoint: add route in `backend/station/runtime/app.py` (`station_router`) or a dedicated router included there (like `reports_router` in `reports/http.py`).
2. Projects-server endpoint: add route in `backend/station/server/projects.py` (`create_projects_app`) or an installer module (like `datalog/` / `sequence_registry.py`).
3. Enforce role checks (`can_engineer`, admin check, or operator check) and `_still_open(context)` where appropriate.
4. Wire frontend calls in `frontend/packages/station-client/src/connection.ts` or the feature's client module.
5. Add backend tests in `backend/tests/station/test_station.py` or `test_projects.py`.

### Adding a simulated PLC

Write it in one file and add one line to the list; the start window and the commands pick it up. The steps are in [`backend/simulators/README.md`](../../backend/simulators/README.md#add-a-simulated-plc).

### Adding an event script action

1. `frontend/packages/model/src/virtual.ts` and `backend/station/automation/script_rules.py` — extend the `Action` union and `parseScripts()` validator, and implement runtime execution in `ScriptEngine` (`backend/station/automation/script_engine.py`).
2. `frontend/apps/hmi/src/features/virtual/Scripts.tsx` — add editor UI for the new action kind.
3. `frontend/packages/model/test/virtual.test.ts`, `contracts/vectors/virtual-vectors.json`, and `backend/tests/station/test_scripts.py`.

## Test and lint commands

Run from the repository root in PowerShell:

```powershell
pnpm --dir frontend typecheck
pnpm --dir frontend lint
pnpm --dir frontend format:check
pnpm --dir frontend test
pnpm --dir frontend build
pnpm --dir frontend test:e2e
uv run black --check backend
uv run ruff check backend
uv run pylint --errors-only backend/station backend/simulators
uv run pytest
```

`pnpm --dir frontend lint` runs ESLint. `pnpm --dir frontend format` writes Prettier output.

- **Frontend logic tests**: `*.test.ts` in each package's `test/` folder, run with Vitest in Node. Shared vectors are in `contracts/vectors/`.
- **Frontend component tests**: `*.test.tsx` in the same folders. They draw a component in a simulated browser, press its buttons and check what it sends. `frontend/testing/` holds the shared setup and `mockApi`, which stands in for the station. `everyWidget.test.tsx` covers a new widget kind by itself: it draws every kind in every look and checks that a read-only account can never write.
- **Browser tests**: `frontend/e2e/*.spec.ts`, run with Playwright against real station servers on ports 4397 to 4399, with empty data in `frontend/e2e/.run/`. They use the built app, so run `pnpm --dir frontend build` first. Windows uses the installed Edge; elsewhere run `pnpm --dir frontend exec playwright install chromium` once. The simulated PLC runs on port 4848; one that is already running there is only read.
- **Coverage**: `pnpm --dir frontend test:coverage` writes `frontend/coverage/index.html`.
- **Backend tests (`backend/tests/station/`)**: `test_*.py` files plus `conftest.py`, run with `pytest`. Tests are grouped by topic, one small file each; what several files need is in `conftest.py` or a `*_setup.py` module, never in another test file. `test_outages.py` runs a simulated PLC, a real projects server and a real client app in separate processes and ends each of them in turn; it takes about 90 seconds. `test_takeover.py` does the same for the server taking over sequences, including a cut cable and a frozen client. Follow either step by step with `-s`, for example `uv run pytest backend/tests/station/test_outages.py -s`.

GitHub runs all of these for every pull request and every push to `main`: `.github/workflows/frontend-checks.yml` and `backend-checks.yml`. When a browser test fails there, download `browser-test-report` from the run; it has a screenshot and a step-by-step trace of the failure.

## Demo plant for development

Use `uptimehmi-opc-demo` to run a local loopback OPC UA PLC simulator:

```powershell
# Heat-pump hot-water cylinder on opc.tcp://127.0.0.1:4848/uptimehmi
uv run --no-sync uptimehmi-opc-demo --plant heating

# With SignAndEncrypt / Basic256Sha256
uv run --no-sync uptimehmi-opc-demo --plant heating --secure
```

The default demo endpoint (`4848`) is pre-approved in `DEMO_ENDPOINTS`.

For several loopback PLCs:

```powershell
uv run --no-sync uptimehmi-opc-farm --count 4
```

A repeatable load check:

```powershell
uv run --no-sync python tools/load_farm.py --count 4 --tags 8 --seconds 8
```

A simulated Modbus TCP device on port 5020:

```powershell
uv run --no-sync uptimehmi-modbus-demo
```

How many projects one server carries, with a simulated PLC and an encrypted OPC UA session of 12 tags for each:

```powershell
uv run --no-sync python tools/load_projects.py --stages 10 20 30 40
```

It stops before the PC runs out of memory (`--keep-free`, in MB). Measured in December 2026 on a 12-core Windows PC with 16 GB:

| Projects | Result |
| --- | --- |
| 10, 20, 30, 40 | All online. Values arrived every 0.51–0.52 s, at worst 0.54 s, with at most 0.4 processor cores in use |
| More than 40 | Not measured. The PC ran low on memory |

Memory is the limit: about 77 MB per project, growing in a straight line. By that estimate 100 projects need about 8 GB for UptimeHMI alone.

## Coding conventions and provenance rule

- **Python**: Python 3.14 type syntax (`type Alias = ...`, `dict[str, Any]`, `X | Y`), Black at line length 100, Ruff rules `E, F, I, W, B, UP, ASYNC, RUF` (`RUF001` ignored for typographic ranges like `1–48`).
- **TypeScript / React**: Strict TypeScript (`tsc --noEmit`), Prettier (`printWidth` 100), ESLint, React 19 functional components, plain CSS files alongside features.
- **Folders**: One job per folder. Backend imports use the real package path (`station.widgets.screens`, `station.opc.mapping`, `station.alarms.notify`).
- **Files**: One concern per file: parse, render, store, or HTTP.
- **Size**: About 400 lines for a React view, about 500 for a Python module. Crossing that is a prompt to look.
- **Calls**: More than four parameters become a named object in TypeScript, or keyword arguments in Python. A React component that needs the whole screen takes one scope object, not a long prop list. At most two chained operations on one line.
- **Types**: Types with more than two fields stay one field per line.
- **Guards**: Guards get their own lines. A one-line if/throw is allowed only for a single obvious check.
- **Comments**: Short. Say what a value is, or why a default exists.
- **Generated files**: `frontend/packages/model/src/widget-kinds.ts`, `frontend/packages/model/src/layoutSchema.ts`, and the layout/widget-card JSON catalogs stay exempt from Prettier.
- **Strict provenance**: All code and documentation in UptimeHMI must be original. Never copy code or text from other HMI projects.

## Related

- [Architecture](architecture.md)
- [Project schema](project-schema.md)
- [Packaging](packaging.md)
- [Demo plant guide](../guide/demo-plants.md)
- [Documentation home](../README.md)
