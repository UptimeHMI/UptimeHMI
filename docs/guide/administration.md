# Administration

This page is for administrators. It covers setting up a server and client PCs, accounts and roles, the permissions matrix, managing projects, network access with HTTPS, backups and moving projects, and where UptimeHMI keeps its files.

## Contents

- [Deployment options](#deployment-options)
- [Set up a server and client PCs](#set-up-a-server-and-client-pcs)
- [Accounts and roles](#accounts-and-roles)
- [Permissions matrix](#permissions-matrix)
- [Manage projects](#manage-projects)
- [Network access without the launcher](#network-access-without-the-launcher)
- [Back up and move projects](#back-up-and-move-projects)
- [Where files live](#where-files-live)
- [Optional hub monitor](#optional-hub-monitor)
- [Build the Windows executable](#build-the-windows-executable)
- [Related](#related)

## Deployment options

| Option | Best for |
| --- | --- |
| Launcher (`uptimehmi-app` or `UptimeHMI.exe`) in server mode, plus client mode on panel PCs | Plant networks. The launcher sets up accounts, HTTPS and certificate pinning for you. |
| `uptimehmi-projects` with environment variables | Scripted or service installations of a projects server. |
| `uptimehmi-station` | A single self-contained station on one PC. |

Every server needs only a browser on the panel PCs. Client mode adds data logging and PC sequence hosting.

> **Warning**
> UptimeHMI is a prototype HMI, not a safety system. Use it on a trusted, isolated network, never on the public Internet. Keep safety functions in the PLC and the machine.

## Set up a server and client PCs

### Server

![The UptimeHMI start window with the Server card, the Client card and the simulated PLCs](../images/start-window.png)

1. On the server PC, open **UptimeHMI** and select **Set up a server** on the **Server** card.
2. Fill in:
   - **Reachable at**: the address of the network card on the plant network. Clients connect to it. **Only this PC** keeps the server private.
   - **Port**: 4188 by default.
   - **Administrator name** and **Password** (at least 14 characters), and **Password again**.
3. Select **Create and start**. The server's pages open in the browser as soon as it answers. The launcher saves the settings and the admin account to `server/server.json`, creates the HTTPS identity under `server/tls`, and starts the projects server.
4. Note the **Fingerprint** on the **Server** card. You need it on every client.

The server announces itself on the local network so clients can find it. If discovery is unavailable, clients can still connect by address.

### Client PCs

1. On each panel PC, open **UptimeHMI**. On the **Client** card, select **Search** and pick a server, or type the **Server address**, for example `192.168.10.20:4188`.
2. Optionally enter the **Project of this PC** (a project ID) to open that project directly.
3. Under **Show screens in**, choose **Browser**, **App window**, or **Full screen** for a dedicated display.
4. Select **Connect**. On the first connection the card shows the server fingerprint. Compare it with the one on the server and select **It matches** only if they are the same. Windows asks you to confirm adding the server's certificate to your trusted certificates.
5. The server's screens open.

The fingerprint is pinned per server address and port. If it changes later, the launcher refuses to connect and shows the expected and received fingerprints. Continue only if your administrator replaced the server.

The card then shows **Connected**, and what this PC logs and runs. Keep the **UptimeHMI** window open or minimised: logging and sequences run in it, not in the browser.

- **Open screens** opens the screens again.
- **Stop sequences** stops any sequence this PC runs, without signing in.
- **Save PLC certificate…** saves the certificate a PLC must accept when this PC logs or runs sequences straight from the PLC.
- **Disconnect** ends logging and sequences on this PC.

If you close the window while something runs, it asks first: **Keep running** minimises it, **Stop everything and close** ends the server, the client and the simulated PLCs of this PC.

For a panel PC that should connect without a click, start `UptimeHMI.exe --client`, for example from a shortcut in the Windows startup folder. It connects to the last server, tries again every 10 seconds until the server answers, and then minimises itself. `UptimeHMI.exe --server` runs a server that is already set up, without a window.

### See which client PCs are alive

The **Client PCs** card on the **System map** lists every PC that logs data or is paired to run sequences. You need the Engineer or Admin role for the whole server. The card appears once there is such a PC; a PC that only shows panels is not listed.

| State | Meaning |
| --- | --- |
| **Connected** | The PC reported within the last 6 seconds. |
| **Lost · server covers** | The PC is silent, and the server [logs in its place](data-and-reports.md#when-a-pc-stops-logging), [is in control of its sequences](server-and-clients.md#let-the-server-take-over), or both. |
| **Lost** | The PC is silent. If it runs a project's sequences, manual PLC writes stay blocked until it is back, unless [server takeover](server-and-clients.md#let-the-server-take-over) is set up. |

When a PC is removed for good, select **Stop covering** so the server stops logging for it.

## Accounts and roles

UptimeHMI has four roles:

| Role | In short |
| --- | --- |
| **Viewer** | Read-only |
| **Operator** | Operates and acknowledges |
| **Engineer** | Designs and configures |
| **Admin** | Everything, plus users, script enabling and notifications |

### Turn on sign-in

A server set up with the launcher asks for an admin account at its first start, so sign-in is on from the beginning. A server you start yourself without accounts lets everybody on that PC in as **Local engineer**. To change that:

1. Open `/projects` on the server PC and select **Set up sign-in** at the top right.
2. On **Users & roles**, enter a username and a password (at least 14 characters), repeat the password and select **Turn on sign-in**.
3. The sign-in page opens. Sign in with the new account and add the other users.

**Sign out** is at the top right of every page, and as an icon next to your name in the side rail. Use it to switch users.

### Manage users in the browser

Admins manage accounts on the **Users & roles** page of the server. Open `/projects` and choose it in the side menu.

- **Add user**: **Username** (letters, digits, `_`, `.`, `-`, up to 40 characters), **Role**, **Password** (at least 14 characters) and optionally **Projects**, a comma-separated list of project IDs. Leave **Projects** empty for access to all projects.
- **Set password** gives a user a new password, for example after they forgot it. You can change your own here too.
- **Change role** with the drop-down in the table, or **Remove** a user.
- Changes apply immediately. A changed or removed user is signed out and must sign in again.
- You cannot remove yourself, change your own role or restrict your own projects, and at least one admin must remain.

When the server was set up with the launcher, changes are saved to `server/server.json`. When you start `uptimehmi-projects` yourself, they are saved to `data/accounts.json`. Only with `UPTIME_HMI_ACCOUNTS` set do changes last just until the server restarts; update your configuration to keep them.

The file holds only a hash of each password (`passwordHash`), from which the password cannot be read. Files of version 0.1.0b2 or older held the passwords in plain text. The server converts them when it starts, and everyone keeps their password. Backups you made before that still hold the old passwords: delete those backups, or give the users new passwords. An older version of UptimeHMI does not start with a converted file.

If the only admin forgets the password, stop the server and add a new one to their entry in that file, for example `"password": "a-new-long-password"`. It replaces the old one, and the server turns it into a hash when it starts. Whoever can change this file can give themselves access, so let only administrators of the PC open the folder.

### Sessions and sign-in

- Sessions last up to 8 hours and end when the server restarts.
- A failed sign-in delays the next attempt briefly.
- On a server bound to `127.0.0.1` without accounts, everyone is signed in automatically as **Local engineer**. This user can also enable scripts and edit notification settings. Do not forward or tunnel such a port.

### Sign-in log

The **Sign-in log** is a page of its own in the side menu of `/projects`. It lists every sign-in, sign-out and refused attempt with time, user, role and the address of the PC. Only admins can see it.

- The log is kept in `data/sign-ins/`, one JSON object per line. After a restart the server continues the newest file. At 5 MB it starts the next one, `sign-ins-0002.jsonl` and so on.
- The page shows the latest 200 entries of a file. **Download** gives you all of them.
- **Delete file** removes a file for good. The log then shows who deleted which file and when. Old files are never deleted by themselves.
- A refused attempt with a name the server does not know shows **Unknown name**, because people sometimes type their password there.
- A session that runs out after 8 hours or ends with a server restart leaves no entry.

Anybody who can open the `data/` folder in Windows can read and delete these files too. Give only administrators access to it.

### Usage ping

When it starts and every 2 hours, the server sends a short message to the UptimeHMI project at `https://ping.uptimehmi.com/v1`. It shows us how many servers run UptimeHMI and which versions they use. **It is on by default, and an admin can turn it off** on the **Usage ping** page in the side menu of `/projects`.

This is all it holds, and the page shows the next message word for word:

| Field | Example | Meaning |
| --- | --- | --- |
| `id` | `9f2c…` | A random number made on this server. It says nothing about you. |
| `version` | `0.1.0b2` | The version of UptimeHMI |
| `days` | `2026-12-31`, `1440` | How many minutes the server ran on each day (UTC) |

- Projects, tags, PLCs, users, names and addresses are never sent. As with every internet connection, the receiver sees your public IP address. It uses it only to limit the number of messages and does not store it.
- The first message goes out when the server starts for the first time. After a restart the next one waits until 2 hours have passed since the last.
- Without internet the minutes stay in `data/usage-ping.json`, for up to 90 days with running time, and are sent when a connection is there. A missing connection changes nothing else.
- Turning it off deletes the ID and everything that was not sent yet. Nothing is counted while it is off.
- To keep even the first message from being sent, set `UPTIME_HMI_USAGE_PING=0`.
- Only the server sends it. Client PCs and standalone stations do not.

The receiver is open source too, in `deploy/ping/`. It deletes the data after 400 days.

### Problem report

When something does not work, a problem report helps us find out why. It is a ZIP file with the version, the state of the server and its projects, and the last part of each file in `logs/`. UptimeHMI only saves it on your PC. **Nothing is sent by itself.**

1. Open the **Problem report** page of the server and select **Download report**. If the server does not start, select **Report a problem** in the start window instead.
2. Open the ZIP file and look through it.
3. Select **Report on GitHub**, describe the problem and drag the file into it. You need a GitHub account, and everybody can read what you write there.

Passwords, keys and certificates are left out. Addresses, folders, and the names of users, PCs and projects that the server knows are replaced: the same user is `user-1` everywhere. Other text stays, such as tag names or what a script wrote to the log. That is why step 2 matters.

A server that was started without the start window writes no log files. Its report then holds only the state.

### Project restrictions

An account with a **Projects** list can open only those projects, and gets its role only there. Restricted users cannot use the `/projects` page; they see their assigned panel links instead. Give them their panel URLs, such as `https://192.168.10.20:4188/projects/line-01/#screens`. A URL alone grants no access.

Project lists apply only to a projects server. A standalone station rejects them.

## Permissions matrix

| Action | Viewer | Operator | Engineer | Admin |
| --- | :---: | :---: | :---: | :---: |
| View screens, trends, alarms, sequences, logic and the activity log | Yes | Yes | Yes | Yes |
| Run, view and download reports | Yes | Yes | Yes | Yes |
| Export the project JSON | Yes | Yes | Yes | Yes |
| Write simulator tags and writable PLC tags | – | Yes | Yes | Yes |
| Check activity-log integrity | – | – | – | Yes |
| Acknowledge, shelve and unshelve alarms | – | Yes | Yes | Yes |
| Apply presets | – | Yes | Yes | Yes |
| Start and stop sequences | – | Yes | Yes | Yes |
| Open **Data logging** and configure logging on own PC | – | Yes | Yes | Yes |
| Open **Screen designer** and **PLC connection** | – | – | Yes | Yes |
| Publish screens, sequences, alarm rules, presets, reports, calculated tags and scripts | – | – | Yes | Yes |
| Map OPC UA variables, set up Modbus, allow HMI writes, connect and disconnect | – | – | Yes | Yes |
| See, download and delete the sign-in log | – | – | – | Yes |
| Allow PLC addresses, set PLC sign-ins, create, install and trust PLC certificates | – | – | – | Yes |
| Create, edit and remove app themes | – | – | Yes | Yes |
| Rename, import or bundle-transfer a project | – | – | Yes | Yes |
| Pair a PC and assign the sequence host | – | – | Yes | Yes |
| Set the data-logging sync plan, select **Sync now** and configure logging on the server | – | – | Yes | Yes |
| List, create, start and stop projects on `/projects` (without a project restriction) | – | – | Yes | Yes |
| Enable, disable and run event scripts | – | – | – | Yes |
| Edit notification settings and send test notifications | – | – | – | Yes |
| Manage users on **Users & roles** | – | – | – | Yes |

Additional conditions apply: commands need an online station; publishing alarm rules, presets and project imports is disabled while a sequence runs; PLC writes follow the [write checks](operating.md#plc-writes-and-locks).

## Manage projects

`/projects` opens the pages of the server. The side menu holds:

| Page | What it shows |
| --- | --- |
| **System map** | The first page. It shows the panels and client PCs, the server, its projects and their PLCs, with lines between them. |
| **Control room** | The projects and how they ran in the last 24 hours. Open, design, start, stop and delete them. |
| **Users & roles** | The accounts. For admins, and for everybody on the server PC while sign-in is off. |
| **Sign-in log** | Who signed in and out. For admins. |
| **Usage ping** | What the server tells the UptimeHMI project, and the switch to turn that off. For admins, and for everybody on the server PC while sign-in is off. |
| **Problem report** | A file to send along when something does not work. For the same people as the usage ping. |

On the **System map** a green line works, a red one leads to something that does not answer, and a grey one is not in use. The menu shows the number of silent PLCs beside **System map**. Point at a project to bring out its lines. Select a running project to open its panel, or a PLC to open **PLC connection**. A small window lists the same boxes without the lines.

![System map with one PLC that does not answer](../images/system-map-alert.png)

![Control room](../images/control-room.png)

The **Control room** says in one sentence how your projects are and lists them, those with a problem first. Use **Find a project** to shorten the list.

| Column | What it shows |
| --- | --- |
| **Project** | The name and the state: **Running**, the number of active alarms, **PLC does not answer**, **Stopped** or **Error**, and since when. |
| The bar | The last 24 hours: green while the project ran, amber while an alarm was active, red while a PLC did not answer or the project had failed, striped while it was stopped. Point at a part to see its times. An empty part is time in which the server itself was off. |
| **Uptime** | The share of that time in which the project ran and its PLCs answered. Time in which someone had stopped the project, or the server was off, does not count. |
| **Panels** | The connected panels. |

Select the name of a project to open its row. It shows the start page with its current values, the latest changes, the panel ID, the number of pages and PLC tags, and links to **PLC connection** and **Alarms**. The first project with a problem is open already; its picture is grey while a PLC does not answer. Custom widgets are left out of the picture.

The server looks at its projects every two seconds and keeps the last 24 hours, also over a restart. The bar of a new project starts empty.

### Create a project

1. Select **New project**.
2. Enter the **Project name** (up to 48 characters). The **Permanent panel ID** is filled in from the name; you can edit it. IDs have 1–40 lowercase letters, digits, `_` or `-`, and start with a letter or digit.
3. Select **Create and start**.

A new project starts with the simulated skid and a starter set of screens. No PLC connects automatically. The panel URL is `/projects/<id>/#screens` and never changes; rename the project later under **Project** without affecting links.

### Start, stop and open

| Button | Effect |
| --- | --- |
| **Start** (**Retry** after an error) | Starts the project's station: restores published data, resets the simulator, leaves OPC UA disconnected and resumes no sequence. |
| **Open** | Opens the operator view. |
| **Design** | Opens the screen designer. |
| **⋯** → **Copy panel link** | Copies the panel URL. |
| **⋯** → **PLC connection**, **Alarms**, **Sequences** | Opens that page of the project. |
| **⋯** → **Stop project** | Stops the project after a confirmation. All its panels go offline and unsaved edits are lost. Disabled while a sequence runs. |

Each project runs in its own worker process. If a worker crashes, the server restarts it; after more than 3 crashes within 5 minutes the project stops with **Stopped after repeated failures. Check the server log.**

After a server restart, the projects that were running start again by themselves, a few at a time, and reopen the PLC connections they had. Projects someone stopped stay **Stopped**, and a sequence never resumes. Set `UPTIME_HMI_RESUME_PROJECTS=0` to start every project by hand. The server refuses to shut down while a sequence runs; finish or stop it first.

### Delete a project

1. **Stop** the project. A running project cannot be deleted.
2. Select **⋯** → **Delete project** in its row. Only admins see it, and the local engineer while the server has no users.
3. Type `delete/` and the project's name, for example `delete/Filling line 1`, then select **Delete this project**.

This removes the project's folder under `data/projects/` for good: screens, history, alarms, reports, certificates, stored PLC sign-ins and the data logged on this server. Approved PLC addresses and logging settings go too. To keep a copy, use **Project** → **Export JSON** first.

- A [project folder](#keep-a-project-under-version-control) you track with Git stays as it is.
- Users who were assigned to the project keep that assignment. A new project with the same ID is open to them again.
- If a client PC runs the project's sequences and is online, make this server the sequence host first.
- With sign-in on, the **Sign-in log** shows who deleted which project.

## Network access without the launcher

A server bound to anything other than `127.0.0.1` requires accounts and HTTPS. Set these variables in the server process before starting it:

| Variable | Value |
| --- | --- |
| `UPTIME_HMI_HOST` | The server's IPv4 address, for example `192.168.10.20` |
| `UPTIME_HMI_PROJECTS_PORT` or `UPTIME_HMI_PORT` | Port for the projects server (4188) or standalone station (4178) |
| `UPTIME_HMI_CERT`, `UPTIME_HMI_KEY` | Paths to the PEM certificate and key. Keep them outside the repository. |
| `UPTIME_HMI_ACCOUNTS` | JSON: `{"name":{"role":"operator","password":"…","projects":["line-01"]}}`. `projects` is optional. Instead of `password` you can give a [`passwordHash`](../reference/configuration.md#server-settings-file-serverserverjson). |

```powershell
$env:UPTIME_HMI_HOST = '192.168.10.20'
$env:UPTIME_HMI_CERT = 'C:\uptimehmi-secrets\server.pem'
$env:UPTIME_HMI_KEY = 'C:\uptimehmi-secrets\server-key.pem'
$env:UPTIME_HMI_ACCOUNTS = Get-Content C:\uptimehmi-secrets\accounts.json -Raw
uv run uptimehmi-projects
```

The certificate must be trusted by the panel PCs and include the server's address or host name. Without all three settings, the server refuses to start with **LAN mode requires UPTIME_HMI_ACCOUNTS, UPTIME_HMI_CERT and UPTIME_HMI_KEY**. You can test named accounts on loopback with `UPTIME_HMI_ACCOUNTS` alone.

Inject passwords from protected configuration, not from scripts in source control. See [Configuration](../reference/configuration.md) and [Security](../reference/security.md).

## Back up and move projects

**Back up the whole server.** Stop the server, then copy the `data/` folder (and `server/` when you use the launcher). These folders contain accounts, private keys, history and the audit-head sidecar next to each station database; protect the copies.

**Export and import one project.** On **Project**:

- **Export JSON** downloads the published screens, sequence, presets, alarm rules and OPC UA configuration. It contains no accounts, history or live values.
- **Import JSON** replaces the published project on all panels after a confirmation (files up to 32 MB). Export first to keep a backup. Engineers only, and not while a sequence runs.

### Keep a project under version control

A project can live as readable files in a folder you choose, such as a Git repository. `station.sqlite` itself is not suited for Git: it is binary and changes every second.

1. Open **Project** and find **Project folder**. Enter the full path of a folder on the server PC, such as `D:\Plants\Line1`, and select **Use this folder**. Only an admin (or the local engineer) can choose it. For a new project you can enter the folder in **New project**.
2. UptimeHMI writes `project.json` there within seconds of each published change, together with the project's own widgets in `widgets/`. Commit and push the files with your usual Git tool; UptimeHMI runs no Git commands.
3. After a `git pull`, the page says that the folder holds another version. Select **Load from folder** to publish it on all panels, or **Keep this version** to write the app's version over the file. A project that is stopped loads a new version when you select **Start**.

To open the project on another PC, clone the repository there and enter the folder in **New project**. The `project.json` in it becomes the new project. Allow the PLC address on **PLC connection** afterwards.

Good to know:

- UptimeHMI never overwrites a change it did not make, and never loads a new version into a running project by itself. After a power cut or server restart the project also comes back as it was.
- If both sides changed, you choose one; the other is replaced. Use Git to merge first when you need both.
- Loading follows the rules of a normal publish: it is refused during a sequence, and a file that switches on a script needs an admin.
- The files hold no history, alarms, users, passwords or certificates. They do hold PLC addresses and tag names, so use a private repository.
- Anyone who can write to the folder can prepare the next version of the project. Give access to the folder accordingly.

**Copy a whole project to another server.** A project is one folder, `data/projects/<id>/`, with its screens, history, alarms, activity log and certificates.

1. Stop both servers. A copy of a running project can be incomplete.
2. Copy the folder `data/projects/<id>/` into `data/projects/` of the other server. You may rename the folder: its name is the project ID in the address, with lowercase letters, digits, `_` and `-`.
3. Start the servers and select **Start** in the row of the new project.
4. On **PLC connection**, allow the PLC address again; the list of allowed addresses is not part of the folder. Then connect.

The copy also contains the project's private key and PLC passwords, so handle it like a password. If original and copy run at the same time, both can write to the same PLC. Let only one of them do so.

**Transfer screens only.** Under **Copy screens to another project** on the **Project** page, engineers can use **Export bundle** and **Import bundle** (up to 32 MB) to copy the screen layout between projects. Import replaces the layout and leaves mappings, alarms and other settings unchanged.

An import never approves an OPC UA endpoint and never connects to a PLC. Check the mappings and connect manually.

## Where files live

Paths are relative to the UptimeHMI home folder: the repository root when you run from source, `%LOCALAPPDATA%\UptimeHmi` for the packaged executable, or the folder in `UPTIME_HMI_HOME`.

| Path | Content |
| --- | --- |
| `data/projects/<id>/` | One project: `station.sqlite` (project, history, alarms, activity), `opc-client/` (OPC UA certificate and key, trusted PLCs, `logins.json` with the PLC sign-ins), `reports/`, `widgets/`, synced `datalog/` and server logging in `datalog-server/` |
| `data/projects/.project-folders.json` | The [folder](#keep-a-project-under-version-control) of each project that has one |
| `data/projects/.uptime.json` | How each project ran in the last 24 hours, for the bars in the Control room |
| `data/station.sqlite`, `data/opc-client/` | Standalone station |
| `data/sign-ins/` | [Sign-in log](#sign-in-log) |
| `data/usage-ping.json` | [Usage ping](#usage-ping): whether it is on, its random ID and what was not sent yet |
| `data/accounts.json` | Users of a server started without the launcher, with the hashes of their passwords |
| `data/opc-demo-heating/` | Simulated PLC certificates |
| `server/server.json`, `server/tls/` | Launcher server settings, accounts and HTTPS identity |
| `simulated-plcs.json` | Who may connect to the simulated PLCs of the start window |
| `client/` | Launcher client settings, pinned fingerprints, data-logging settings and outbox, PC sequence host state and its `opc-client/` |
| `logs/` | Output of each part of the start window (`server.log`, `client.log`, `plc-heating.log`) |

All of these are excluded from git. Never commit them.

## Optional hub monitor

`uptimehmi-hub` is a separate, read-only monitor that receives 1 Hz samples from enrolled standalone stations, including quality and source timestamps when the station sends them. It cannot send commands or change projects. Configure it with `UPTIME_HMI_HUB_PASSWORD`, `UPTIME_HMI_HUB_TOKENS` and, on each station, `UPTIME_HMI_STATION_ID`, `UPTIME_HMI_STATION_TOKEN` and `UPTIME_HMI_HUB_URL`. The station's **Project** page shows the **Hub sync** state. See [Configuration](../reference/configuration.md#hub-monitor).

## Build the Windows executable

`deploy\desktop\build.cmd` builds the client and compiles `dist_nuitka\UptimeHMI.exe`. The first build can take an hour or more. See [Packaging](../reference/packaging.md), including the [Windows long-path workaround](../reference/packaging.md#windows-long-path-workaround).

## Related

- [Getting started](getting-started.md)
- [Operating the HMI](operating.md)
- [Security reference](../reference/security.md)
- [Configuration reference](../reference/configuration.md)
- [Packaging reference](../reference/packaging.md)
