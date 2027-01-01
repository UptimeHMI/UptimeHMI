# Security

UptimeHMI is designed for local-first plant networks where browser panels interact with live PLC equipment. Security controls are enforced server-side on every request, with fail-safe gating on PLC writes, strict same-origin headers, and sandboxed isolation for custom graphics and widgets.

## Contents

- [Threat model summary](#threat-model-summary)
- [Authentication, sessions, and roles](#authentication-sessions-and-roles)
- [HTTP security headers and request guard](#http-security-headers-and-request-guard)
- [TLS and client pairing](#tls-and-client-pairing)
- [OPC UA security and endpoint approval](#opc-ua-security-and-endpoint-approval)
- [PLC write gating and audit log](#plc-write-gating-and-audit-log)
- [SVG sanitisation](#svg-sanitisation)
- [Custom widget sandboxing](#custom-widget-sandboxing)
- [Reports, notifications, and expressions](#reports-notifications-and-expressions)
- [Known limitations](#known-limitations)
- [Related](#related)

## Threat model summary

- **Network exposure**: Loopback-only (`127.0.0.1`) runs may omit TLS and accounts for local demos; binding to any non-loopback IPv4 address is refused at startup unless `UPTIME_HMI_ACCOUNTS`, `UPTIME_HMI_CERT`, and `UPTIME_HMI_KEY` are all configured. `0.0.0.0` is never accepted.
- **Cross-site and DNS-rebinding attacks**: Blocked by `Guard` via `Host`, `Origin`, `Sec-Fetch-Site`, and `Content-Type: application/json` checks.
- **Accidental or concurrent PLC writes**: Prevented by opt-in `writable` flags, optimistic concurrency (`expected`), sequence interlocks, and fail-safe `plcLock` when a client PC hosts sequences.
- **Untrusted content in screens**: Inline SVGs pass through an allowlist sanitiser; custom widget plugins execute in an opaque-origin sandboxed `<iframe>` with no network access.

## Authentication, sessions, and roles

- **Accounts**: Configured via `UPTIME_HMI_ACCOUNTS` (or `server/server.json`, or `data/accounts.json` for users created on the page). Without any, a loopback server treats every visitor as the local engineer until that person creates the first admin. Passwords must be at least 14 characters. Only a salted scrypt hash of each (`N=2^14, r=8, p=1`) is kept in memory and in the files; passwords in plain text, from an older version or typed by hand, are replaced when the server starts. An unknown name takes as long to refuse as a wrong password. Failed logins trigger a 1.5 s global cooldown (`429`).
- **Sessions**: Random 256-bit hex tokens (`secrets.token_hex(32)`) stored in memory with an 8-hour lifetime (`SESSION_MS`). Cookies use `HttpOnly; SameSite=Strict; Path=/`, plus `Secure` and the `__Host-` prefix when TLS is active.
- **Sign-in log**: The projects server records sign-ins, sign-outs and refused attempts in `data/sign-ins/*.jsonl`, readable and deletable through the API by Admins only. A deletion is logged. Passwords and unknown names are never written. The files are not tamper-evident against somebody with access to the data folder.
- **Usage ping**: The projects server sends its version and running time per day under a random ID to `ping.uptimehmi.com` when it starts and every 2 hours, unless an Admin or `UPTIME_HMI_USAGE_PING=0` turned it off. It is a one-way HTTPS request: the answer is not read, and nothing is downloaded or updated. See [Usage ping](../guide/administration.md#usage-ping).
- **Problem report**: `station.support` replaces known names, addresses, paths and keys before anything is written to the ZIP file. Only an Admin or the person at the start window can make one, and it is never sent by itself. Free text can still hold something private, so a person must look through it.
- **Revocation**: Editing or deleting an account immediately revokes all of its other active sessions. SSE streams check `identity.valid()` on every broadcast and close with `event: expired` when a session ends.
- **Roles (server-side enforced)**:
  - `viewer`: Read-only access to screens, history, and reports; cannot send commands or log data.
  - `operator`: Can write tags, acknowledge/shelve alarms, apply presets, start/stop sequences, and issue data-logging/sequence-run grants.
  - `engineer`: All operator permissions plus publishing projects, controlling OPC UA connections, browsing OPC UA nodes, managing projects (when not project-restricted), and pairing sequence-host PCs.
  - `admin`: All engineer permissions plus managing user accounts, configuring/testing notifications, and enabling/running event scripts.
- **Worker isolation**: `uptimehmi-projects` strips all `UPTIME_HMI_*` environment variables (including `UPTIME_HMI_ACCOUNTS`) before spawning `station.server.worker`, passing only a per-worker 256-bit `UPTIME_HMI_WORKER_SECRET` verified with `hmac.compare_digest`.

## HTTP security headers and request guard

`Guard` (`backend/station/server/guard.py`) wraps every HTTP response on station, projects, and hub servers:

- Sets `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, and `Content-Security-Policy` (unless the route provides a stricter policy, such as `FRAME_CSP`).
- **Station/projects CSP (`STATION_CSP`)**:
  `default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: http: https:; connect-src 'self' http://127.0.0.1:*; frame-ancestors 'none'; base-uri 'none'`
- **Hub CSP (`HUB_CSP`)**:
  `default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'`
- **Request checks**: Rejects non-localhost `Host` headers when TLS is off, rejects cross-site `Sec-Fetch-Site` values (anything other than `none` or `same-origin`), and requires `Origin == expected` and `Content-Type: application/json` on all `POST` requests (except hub sample ingestion).

## TLS and client pairing

- `uptimehmi-app --server` generates a server-specific P-256 ECDSA CA with critical `NameConstraints` restricted to `<host>/32`, so the CA cannot sign certificates for any other IP or hostname.
- Private keys are written with `0o600` permissions where supported.
- Clients verify the CA SHA-256 fingerprint out-of-band on first connection and pin it in `client/client.json`; subsequent connections refuse any mismatched CA fingerprint.
- Client logger and sequence host HTTP clients set `trust_env=False` and `follow_redirects=False` so system proxies or redirects cannot intercept Bearer tokens or grants.

## OPC UA security and endpoint approval

- **Project folder**: Only an Admin points the server at a folder. Folders inside the data folder are refused, only `project.json` and widget files are read or written, and a version from there passes the same checks and role rules as a publish.
- **Endpoint allowlist**: Stations only connect to endpoints listed in `DEMO_ENDPOINTS` plus `UPTIME_HMI_OPC_ENDPOINTS` on a standalone station. On a projects server an Admin allows addresses per project on **PLC connection** (`data/projects/.plc-addresses.json`), on top of `UPTIME_HMI_PROJECT_ENDPOINTS`. Credentials in `opc.tcp://` URLs are rejected.
- **Security mode**: `OpcLink` supports `SignAndEncrypt` with `Basic256Sha256` using per-station client certificates under `<project>/opc-client/` and an explicit server certificate trust store.
- **Main PC**: A client PC that runs a project holds a copy of it and serves its screens on `127.0.0.1` only. It knows the people who used the project there by a scrypt check value of their password. The copy is deleted when the project moves away. Nobody can change a project there, and engineers act as operators.
- **Trust decisions**: An Admin trusts a rejected PLC certificate by its fingerprint. Allowing, removing, trusting and distrusting are logged in the project's activity log. Client PCs receive the trusted certificates over their pinned HTTPS connection to the server and accept no others by themselves.
- **PLC sign-in**: An Admin sets a user name and password per allowed address. It is kept in `opc-client/logins.json`, never returned by the API, and sent only over the encrypted session to that address. A client PC that hosts the project's sequences receives it; PCs with only a data-logging grant do not. A refused sign-in is retried only every 10 minutes, so it cannot lock the PLC user.
- **Own certificate**: Generated per project (RSA, 10 years) or installed by an Admin. It changes only on an Admin's request. The private key stays in `opc-client/own/private/`.
- **Modbus TCP** has no authentication or encryption, and no address allowlist: an Engineer chooses the device address, and **Test connection** makes the server open a TCP connection to it. Keep Modbus devices on an isolated network and give the Engineer role only to people who may reach them.
- **Strict typing**: `to_variant()` encodes values strictly to the PLC node's `VariantType` and range without rounding or clamping; 64-bit integers outside JavaScript's safe integer range (`2^53`) are rejected.

## PLC write gating and audit log

Every manual PLC write (`plc_write` in `runtime/plc_writes.py`) must pass all of the following checks before `OpcLink.write()` is called:

1. Caller role is not `viewer`.
2. If the mapping lists `writeRoles`, the caller's role is in that list.
3. No sequence is running on the station.
4. `Station.plc_lock` is empty — if a client PC hosts sequences, manual PLC writes are blocked unless that PC has reported `"idle"` within `ONLINE_MS` (5 s); offline or silent hosts fail closed.
5. The OPC UA mapping has `writable: true`.
6. The OPC UA session is `online` and the tag has a valid, non-faulted reading.
7. Value matches the tag's type, is finite, and is within `[min, max]`.
8. `expected` equals the current value (optimistic concurrency).
9. Writes are never queued across disconnects and time out after `WRITE_TIMEOUT = 3.0` s.

Event scripts (`Station.script_write`) enforce the same sequence, `plcLock`, `writable` and `writeRoles` rules (scripts write as `admin`), and can only be enabled or run by `admin` (or local engineer). Sequence writes use the role of the operator who started the run. Every rejected, failed, or succeeded write leaves an entry in `station.sqlite`'s `entries` table.

## SVG sanitisation

`sanitize_svg()` (`backend/station/widgets/svg.py` and `frontend/packages/model/src/svg.ts`) applies an allowlist of 48 SVG elements:

- Strips `script`, `foreignObject`, `iframe`, `object`, `embed`, `noscript`, `template`, and `metadata` along with their contents.
- Strips all `on*` event handler attributes.
- Decodes HTML hex/decimal/named entities before checking attribute values, blocking `javascript:`, `vbscript:`, and non-raster `data:` URLs (only `data:image/(png|jpe?g|gif|webp);` is allowed).
- Blocks `<animate>`/`<set>` targeting `href` or `xlink:href` (`attributeName`).
- Strips `@import` and script URLs from `<style>` blocks.

## Custom widget sandboxing

- Plugin manifests and scripts are resolved with `Path.resolve(strict=True)` and `is_relative_to()` to prevent path traversal and symlink escapes. Size limits: 64 KiB manifest, 512 KiB script.
- Served inside `/api/custom-widgets/{plugin_id}/frame` with `FRAME_CSP`:
  `sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; frame-ancestors 'self'`
- Because `allow-same-origin` is omitted, the iframe runs in an opaque origin and cannot access cookies, `localStorage`, or the parent DOM.
- Writes requested via `window.uptime_hmi.write(tag, value)` send a `postMessage` to the parent panel, which forwards them through `POST /api/command` with full role, lock, and audit checks.

## Reports, notifications, and expressions

- **Reports**: `render_html()` escapes all dynamic text with `html.escape()`. `render_csv()` prefixes cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r` with `'` to prevent spreadsheet formula injection.
- **Notifications**: SMTP passwords are stored in `station.sqlite` (`settings['notify']`) and never returned to browsers; `GET /api/notify` returns `passwordSet: boolean` only. Webhook templates fill `{{name}}` placeholders inside parsed JSON strings before re-serializing, preventing JSON injection.
- **Expressions**: `expressions.py` and `frontend/packages/model/src/expressions.ts` use a hand-written tokenizer and recursive-descent parser over a fixed grammar (`MAX_NESTING = 32`). `eval` and `exec` are never used; identifiers only resolve tag values.

## Known limitations

- PLC passwords in `opc-client/logins.json` and SMTP passwords in `station.sqlite` are stored in plaintext, because the server needs them to sign in elsewhere. Protect host filesystem permissions accordingly.
- An account password given as `password` in `UPTIME_HMI_ACCOUNTS` is in plaintext wherever you keep that variable. Give a `passwordHash` instead.
- Sessions are stored in process memory and cleared on server restart.
- Data-logging and sequence-host Bearer grants (`grants.json`) and machine tokens (`hosts.json`) store only SHA-256 hashes, but do not expire automatically until revoked or replaced.
- `STATION_CSP` allows `img-src http: https:` so camera widgets can display network camera streams, and `connect-src http://127.0.0.1:*` for the local client data logger.

## Related

- [Configuration](configuration.md)
- [API reference](api.md)
- [Administration guide](../guide/administration.md)
- [Documentation home](../README.md)
