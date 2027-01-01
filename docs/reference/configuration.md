# Configuration

UptimeHMI is configured through command-line entry points, environment variables, and (when launched via `uptimehmi-app`) JSON files under `server/` and `client/`. Network-facing modes enforce HTTPS and named accounts at startup.

## Contents

- [CLI entry points](#cli-entry-points)
- [Environment variables](#environment-variables)
- [Server settings file (`server/server.json`)](#server-settings-file-serverserverjson)
- [TLS, certificates, and pairing](#tls-certificates-and-pairing)
- [Ports and defaults](#ports-and-defaults)
- [Related](#related)

## CLI entry points

Defined in `pyproject.toml` under `[project.scripts]` plus internal module entry points:

### `uptimehmi-app` (`station.client.launcher:main`)

Desktop launcher. Without a flag it opens the start window (`station.client.start_panel`, a pywebview/WebView2 window) which is its only window. The server and the simulated PLCs run as this same program with the flags below, one process per part, logging to `logs/<part>.log`. The client part runs inside the start window's process (`station.client.session`). A second start brings the open window to the front.

| Flag | Description |
|---|---|
| `--server` | Run as the projects server without a window (opens the start window with its setup form if `server/server.json` is missing). |
| `--client` | Open the start window and connect to the last server: start the local data logger and sequence host and open the screens. Tries every 10 seconds until the server answers, then minimises the window. |
| `--opc-demo heating [...]` | Run a simulated PLC, like `uptimehmi-opc-demo --plant ...`; further `uptimehmi-opc-demo` options pass through. |
| `--modbus-demo [--host IP]` | Run the simulated Modbus TCP tank, like `uptimehmi-modbus-demo`. |
| `--worker ...` | Internal mode used by packaged builds (which lack `python -m`) to spawn `station.server.worker`. |

`--server` and `--client` are mutually exclusive.

### `uptimehmi-projects` (`station.cli:projects`)

Runs the multi-project supervisor serving `data/projects`. Takes no CLI flags; configured entirely via environment variables.

### `uptimehmi-station` (`station.cli:station`)

Runs a single standalone station serving `data/station.sqlite` (or `data/stations/<id>/station.sqlite` when `UPTIME_HMI_STATION_ID` is set). Takes no CLI flags; configured via environment variables.

### `uptimehmi-hub` (`station.cli:hub`)

Runs the read-only monitor hub serving `data/hub.sqlite`. Takes no CLI flags; configured via `UPTIME_HMI_HUB_*` environment variables.

### `uptimehmi-opc-farm` (`simulators.cli:opc_farm`)

Starts several loopback OPC UA PLCs for multi-endpoint projects and load checks.

| Flag | Default | Description |
|---|---|---|
| `--count N` | `4` | How many PLCs to start (1–50). |
| `--base-port PORT` | `4850` | First loopback port. |
| `--tags N` | `8` | Numeric tags on each PLC. |

### `uptimehmi-opc-demo` (`simulators.cli:opc_demo`)

Runs the OPC UA PLC simulator, by default for this PC only.

| Flag | Default | Description |
|---|---|---|
| `--plant heating` | `heating` | Plant model to simulate (`heating` on port `4848`). |
| `--port PORT` | `4848` | TCP port to listen on. |
| `--secure` | Off | Enable `SignAndEncrypt` / `Basic256Sha256`. Required when `--port` differs from the plant's default port, and for `--host` and `--login`. |
| `--host IP` | `127.0.0.1` | IPv4 address of this PC to listen on, so other PCs can connect. |
| `--login NAME:PASSWORD` | Off | The only user the PLC lets in. |

### `uptimehmi-modbus-demo` (`simulators.cli:modbus_demo`)

Runs a simulated Modbus TCP device, by default for this PC only.

| Flag | Default | Description |
|---|---|---|
| `--device modbus` | `modbus` | Device to simulate (`modbus` is the tank, on port `5020`). |
| `--host IP` | `127.0.0.1` | IPv4 address of this PC to listen on, so other PCs can connect. |

### `python -m station.server.worker`

Internal per-project worker spawned by `uptimehmi-projects`. Reads `UPTIME_HMI_WORKER_SECRET` (minimum 32 characters) from the environment and removes it immediately.

| Flag | Required | Default | Description |
|---|---|---|---|
| `--database PATH` | Yes | — | Path to the project's `station.sqlite`. |
| `--station-id ID` | Yes | — | Project/station identifier (used in log formatting). |
| `--opc-root PATH` | Yes | — | Directory for OPC UA client certificate, key, and trust store. |
| `--endpoints CSV` | No | `""` | Comma-separated approved OPC UA endpoint URLs for this project. |
| `--sequence-host NAME` | No | `""` | Display name of the client PC hosting this project's sequences (`""` = server). |

## Environment variables

### Station and projects server

| Variable | Applies to | Default | Description |
|---|---|---|---|
| `UPTIME_HMI_HOST` | `station`, `projects` | `127.0.0.1` | Specific IPv4 bind address (`0.0.0.0` is rejected). Non-loopback requires `UPTIME_HMI_ACCOUNTS`, `UPTIME_HMI_CERT`, and `UPTIME_HMI_KEY`. |
| `UPTIME_HMI_PORT` | `station` | `4178` | TCP port (1–65535) for `uptimehmi-station`. |
| `UPTIME_HMI_PROJECTS_PORT` | `projects` | `4188` | TCP port (1–65535) for `uptimehmi-projects`. |
| `UPTIME_HMI_ACCOUNTS` | `station`, `projects` | Unset (local engineer) | JSON object mapping username to `{ "role", "password" or "passwordHash", "projects"? }`. While set, `projects` ignores `data/accounts.json`, where users created on the page are kept. Required for HTTPS and LAN mode. |
| `UPTIME_HMI_CERT` | `station`, `projects` | Unset | Path to PEM TLS certificate file (must be paired with `UPTIME_HMI_KEY` and `UPTIME_HMI_ACCOUNTS`). |
| `UPTIME_HMI_KEY` | `station`, `projects` | Unset | Path to PEM TLS private key file. |
| `UPTIME_HMI_OPC_ENDPOINTS` | `station` | `""` | Comma-separated list of approved `opc.tcp://` endpoints in addition to built-in demo endpoints. |
| `UPTIME_HMI_PROJECT_ENDPOINTS` | `projects` | `"{}"` | JSON object mapping `project_id` to an approved `opc.tcp://` endpoint URL, in addition to the addresses allowed on the **PLC connection** page. |
| `UPTIME_HMI_RESUME_PROJECTS` | `projects` | `1` | `0` leaves every project stopped after a server restart instead of starting those that ran. |
| `UPTIME_HMI_DEMO_PROJECT` | `projects` | `1` | `0` starts a new installation without the [demo project](../guide/demo-plants.md). |
| `UPTIME_HMI_USAGE_PING` | `projects` | `1` | `0` keeps the [usage ping](../guide/administration.md#usage-ping) off. The page can then not turn it on. |
| `UPTIME_HMI_STATION_ID` | `station` | Unset | Safe ID (`[a-z0-9][a-z0-9_-]{0,39}`, no Windows device names). Moves DB to `data/stations/<id>/station.sqlite` and enables hub sync. |
| `UPTIME_HMI_HUB_URL` | `station` | Unset | Canonical bare HTTPS origin of `uptimehmi-hub` (HTTP allowed only for `127.0.0.1`). |
| `UPTIME_HMI_STATION_TOKEN` | `station` | Unset | 32–128 character Bearer token matching the hub's `UPTIME_HMI_HUB_TOKENS` entry for `UPTIME_HMI_STATION_ID`. |
| `UPTIME_HMI_TIMESCALE_DSN` | `station`, `projects` | Unset | Optional TimescaleDB/Postgres DSN. Samples stay in SQLite unless this is set, the optional `timescale` extra (`psycopg`) is installed (`uv sync --extra timescale`) and the server answers. |
| `UPTIME_HMI_INFLUX_URL` | `station`, `projects` | Unset | Optional InfluxDB URL. Used only when set and reachable. A missing driver or unreachable server leaves SQLite in place. |
| `UPTIME_HMI_INFLUX_TOKEN` | `station`, `projects` | Unset | InfluxDB token, when Influx is enabled. |
| `UPTIME_HMI_INFLUX_ORG` | `station`, `projects` | Unset | InfluxDB organisation. |
| `UPTIME_HMI_INFLUX_BUCKET` | `station`, `projects` | `uptime_hmi` | InfluxDB bucket. |
| `UPTIME_HMI_RETENTION_DAYS` | `station`, `projects` | `7` | Days of raw samples to keep (1–3650). |

### Hub monitor

| Variable | Default | Description |
|---|---|---|
| `UPTIME_HMI_HUB_HOST` | `127.0.0.1` | Specific IPv4 bind address (`0.0.0.0` rejected). Non-loopback requires cert and key. |
| `UPTIME_HMI_HUB_PORT` | `4179` | TCP port (1–65535). |
| `UPTIME_HMI_HUB_CERT` | Unset | Path to PEM TLS certificate file. |
| `UPTIME_HMI_HUB_KEY` | Unset | Path to PEM TLS private key file. |
| `UPTIME_HMI_HUB_PASSWORD` | Required | 32–128 character password for HTTP Basic auth (`viewer:<password>`). |
| `UPTIME_HMI_HUB_TOKENS` | Required | JSON object mapping `station_id` to unique 32–128 character Bearer tokens (must differ from `UPTIME_HMI_HUB_PASSWORD`). |

### Launcher and build

| Variable | Default | Description |
|---|---|---|
| `UPTIME_HMI_HOME` | `./` (source) or `%LOCALAPPDATA%\UptimeHmi` (packaged) | Base directory for `logs/`, `server/`, `client/`, and `data/`. |
| `UPTIME_HMI_WORKER_SECRET` | Set by supervisor | Per-worker 64-hex-char shared secret; stripped from worker environment after read. All other `UPTIME_HMI_*` variables are stripped before spawning workers. |
| `UPTIME_HMI_RELEASE_PY` | `.venv\Scripts\python.exe` | Optional Python executable override for `deploy/desktop/build.cmd`. |
| `UPTIME_HMI_BUILD_JOBS` | Unset | How many files `deploy/desktop/build.cmd` compiles at once. Unset compiles one at a time with little memory. |

## Server settings file (`server/server.json`)

Created by `uptimehmi-app --server` on first run and updated atomically when accounts are edited in Users & roles:

```json
{
  "host": "192.168.1.20",
  "port": 4188,
  "accounts": {
    "admin": {
      "role": "admin",
      "passwordHash": "<hash made by UptimeHMI>"
    },
    "line1-op": {
      "role": "operator",
      "passwordHash": "<hash made by UptimeHMI>",
      "projects": ["line-1"]
    }
  }
}
```

- **Username**: 1–40 ASCII characters matching `[\w.-]{1,40}`.
- **`role`**: One of `viewer`, `operator`, `engineer`, `admin`.
- **`passwordHash`**: Salted scrypt hash of the password, written by UptimeHMI. To use one in `UPTIME_HMI_ACCOUNTS`, create the user on **Users & roles** of a server and copy it from its file.
- **`password`** (instead of `passwordHash`, or to replace it): A new password of at least 14 characters in plain text. The server replaces it by its hash at the next start. In `UPTIME_HMI_ACCOUNTS` it stays as you wrote it.
- **`projects`** (optional, projects server only): Non-empty list of safe project IDs restricting the account to those panels. Omitting `projects` grants access to all projects.

> **Note**
> Never commit `server/server.json` or share real account passwords or hashes. When `uptimehmi-projects` is started directly without `accounts_file`, account edits made in the UI apply in memory only until restart.

## TLS, certificates, and pairing

When running via `uptimehmi-app --server`, `pairing.server_identity()` manages TLS under `server/tls/`:

- **Private CA**: Generates a P-256 ECDSA authority (`authority.pem`, `authority.key`, valid 10 years) with critical `NameConstraints` restricting it to `<host>/32`.
- **Leaf certificate**: Issues a P-256 ECDSA server certificate (`server.pem` containing leaf + CA chain, `server.key`, valid 397 days) with an IPv4 `SubjectAlternativeName`. Reissued automatically when missing, moved, or within 30 days of expiry.
- **LAN discovery**: Listens on UDP port `4189` (`DISCOVERY_PORT`) and answers `UPTIMEHMI?` broadcast probes with `{ name, host, port, authority }` (the CA's SHA-256 fingerprint formatted as 4-hex-char colon-separated groups).
- **Client pairing**: On first connection, the client fetches the unverified chain, displays the authority SHA-256 fingerprint for operator confirmation, installs it into the Windows Current User Root store (`certutil -user -addstore Root`), pins the fingerprint in `client/client.json`, and reconnects with full verification against the pinned CA. If a previously pinned `host:port` presents a different fingerprint, connection is refused.

## Ports and defaults

| Service | Default host | Default port | Protocol |
|---|---|---|---|
| Standalone station (`uptimehmi-station`) | `127.0.0.1` | `4178` | HTTP (or HTTPS with cert/key) |
| Hub monitor (`uptimehmi-hub`) | `127.0.0.1` | `4179` | HTTP (or HTTPS with cert/key) |
| Projects server (`uptimehmi-projects`, `uptimehmi-app --server`) | `127.0.0.1` (or selected LAN IP) | `4188` | HTTP (or HTTPS with cert/key) |
| LAN discovery (`pairing.serve_discovery`) | `0.0.0.0` | `4189` | UDP broadcast |
| Demo PLC — heating (`uptimehmi-opc-demo --plant heating`) | `127.0.0.1` | `4848` | `opc.tcp` |
| Project worker (`station.server.worker`) | `127.0.0.1` | Ephemeral (`0`) | HTTP (internal loopback) |

## Related

- [Architecture](architecture.md)
- [Security](security.md)
- [Packaging](packaging.md)
- [Administration guide](../guide/administration.md)
- [Getting started](../guide/getting-started.md)
- [Documentation home](../README.md)
