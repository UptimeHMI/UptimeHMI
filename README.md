<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/uptimehmi-logo-dark.svg">
  <img src="assets/brand/uptimehmi-logo-light.svg" alt="UptimeHMI" width="420">
</picture>

# UptimeHMI

**Open-source HMI built to keep going when a server/client stops.**

One server looks after all your machines. A client PC beside a machine can run that machine's project by itself. If the server goes off, the client PC carries on. If the client PC goes off, the server is still there.

Operators need only a browser. Everything runs on your own PCs and network, without a cloud. The only thing the server sends out by itself is a small [usage ping](docs/guide/administration.md#usage-ping) with its version and running time, which an admin can turn off.

![The system map: a client PC and browser panels on the left, the server in the middle, and its projects with their PLCs on the right](docs/images/system-map.png)

[How it works](#how-the-server-and-client-work) · [Try it on your PC](#try-it-on-your-pc) · [Documentation](docs/README.md) · [Roadmap](docs/ROADMAP.md) · [Website](https://uptimehmi.com/)

|                  |                                                                                                                                |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| **Platform**     | Windows only for now. macOS and Linux support will follow, see the [roadmap](docs/ROADMAP.md).                                 |
| **Price**        | Free, for companies too. See [License and price](#license-and-price).                                                          |
| **License**      | Open source under the [GNU AGPL](LICENSE), version 3 or later                                                                  |
| **Contributing** | Welcome. By opening a pull request you accept the [contributor terms](docs/CONTRIBUTOR-TERMS.md).                              |

## How the server and client work

![Control room PCs, a tablet and a phone connect to the server. The server connects to the PLC of every machine over OPC UA or Modbus TCP. Where a machine has a main PC beside it, that PC stays in step with the server and also has its own link to the PLC.](docs/images/architecture.png)

|                     | What it does                                                                                                  |
| ------------------- | ------------------------------------------------------------------------------------------------------------- |
| **Server**          | Runs all your projects, serves the screens, and keeps the settings, users and history                         |
| **Main PC**         | A client PC beside the machine. It has its own connection to the PLC and runs the sequences and event scripts |
| **Other PCs**       | Show the screens. As a client PC they can also log data to files                                              |
| **Browser panel**   | Shows the screens of the server. Nothing to install                                                           |

The server alone is enough to start. Add a main PC for a machine that has to keep running when the server or the network does not.

### What happens when something stops

| What stops                      | What happens                                                                                                                                                                                            |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **The server or its network**   | After about 5 seconds the main PC moves to its own screens. Operators can still watch, acknowledge alarms, write to the PLC and run sequences there. Settings cannot be changed until the server is back |
| **The server comes back**       | The main PC sends what the server missed: up to 30 days of samples and alarms, and the activity log                                                                                                     |
| **The main PC**                 | The server keeps the screens, alarms and history going, and logs data in place of the PC. With [server takeover](docs/guide/server-and-clients.md#let-the-server-take-over) set up, it can also control the PLC |
| **One project crashes**         | The server starts it again, and stops it if it keeps crashing. Each project runs in a process of its own, so the others carry on                                                                                                           |

![The main PC with the server switched off: a message says that the server is off and this PC carries on, and the plant screen stays live](docs/images/server-off.png)

Good to know:

- A project has one main PC at most. Without a main PC, its panels need the server.
- Until server takeover is set up, writes to the PLC stay blocked while the main PC is lost. This stops two PCs from controlling one machine.
- Server takeover needs four variables and a small function block in your PLC, because the PLC decides who is in control. It works with the simulated PLC and has not been tried on a real one yet.

### Set it up

Every PC uses the same start window. The **Server** card runs a server on this PC, and the **Client** card connects this PC to one.

![The UptimeHMI start window with the Server card, the Client card and the simulated PLCs](docs/images/start-window.png)

1. **On the server PC**, start `uv run uptimehmi-app`. On the **Server** card, select **Set up a server** and follow the steps. It creates the admin account and the HTTPS certificate.
2. **On the PC beside the machine**, start `uv run uptimehmi-app`. On the **Client** card, search for the server, compare the fingerprint and select **Connect**.
3. **Open your project on that PC** and select **Set up the main PC** in the bar at the top, then **Make this PC the main PC**.
4. **Let the PLC trust that PC.** An OPC UA PLC needs its certificate. Modbus needs nothing.
5. **Test it.** With the machine in a safe state, switch the server off and watch the main PC carry on.

![The Sequences page shows which PC runs the project, and that its PLC and server connections work](docs/images/main-pc.png)

The full guide is in [Server and client PCs](docs/guide/server-and-clients.md). To set up accounts and the network, see [Administration](docs/guide/administration.md#set-up-a-server-and-client-pcs).

## Build your screens in the browser

Draw a screen on the canvas: drag widgets into place, connect them with pipes and bind them to PLC tags. The values on the canvas are live while you work.

![In the screen designer, a heat pump, a tank and a heating loop are placed on a new page and joined with pipes. A setpoint, a pump switch, a speed slider, a gauge and a trend are added. On the live screen, the water stops when the pump is switched off](docs/images/design.gif)

![The canvas editor: the screen tree on the left, a plant screen with a selected tank in the middle, and the settings of the tank on the right](docs/images/designer.png)

|                                                                                          |                                                                                          |
| ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| ![The widget picker with its groups](docs/images/designer-widgets.png)                   | ![A plant screen previewed at the width of a phone](docs/images/designer-phone.png)      |
| **71 widgets** in groups, from tanks and valves to charts, or add your own               | **Preview** the same page on a desktop, tablet or phone                                  |

- **Decide what a widget does:** open a page, a pop-up or a trend on a click, ask before writing to the PLC, limit it to some roles, or show it only while a tag is on.
- **Design on a second screen:** open the designer in its own window, or full screen.
- **See problems early:** the status bar counts what would stop a save, and one click takes you to the widget.

More in [Screen designer](docs/guide/screen-designer.md).

## Run them all from one place

The **System map** shows your panels, client PCs, server, projects and PLCs, and how they are connected. Green works, red does not answer. You see at a glance where the problem is.

![The system map with one PLC that does not answer: its line and box are red, and the menu counts it](docs/images/system-map-alert.png)

The **Control room** shows how every project on the server ran in the last 24 hours, with the ones that need you first. Open, design, start and stop them here.

- **One sentence** at the top says what is wrong and for how long.
- **A bar for each project** is green while it ran, amber during an alarm, red while a PLC did not answer and striped while it was stopped.
- **Open a row** to see the live start page, the latest changes, and links to the PLC connection and the alarms.

![The Control room with five projects, one of which has a PLC that does not answer](docs/images/control-room.png)

## For the operator

![An operator changes the setpoint and the pump speed, switches the pump off, acknowledges the low flow alarm and starts the pump again](docs/images/operate.gif)

|                                                                                          |                                                                                          |
| ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| ![Operator screen of a hot water plant](docs/images/hot-water-overview.png)              | ![Controls of the plant](docs/images/hot-water-controls.png)                             |
| **Live screens**, also on tablets and phones                                             | **Controls** that write to the PLC                                                       |
| ![Dashboard with the tank temperature trend, the heat pump, the tank, the heating loop, the settings and the alarms](docs/images/hot-water-dashboard.png) | ![Reports page with a daily report](docs/images/reports.png) |
| **Dashboards** that bring values and controls together                                   | **Reports** on a schedule or when you need one                                           |
| ![Trends page with three temperatures](docs/images/trends.png)                           | ![Alarms page with an active alarm](docs/images/alarms.png)                              |
| **Trends and history**, with data logging to files                                       | **Alarms** with acknowledgement, shelving, email and webhooks                            |

UptimeHMI talks to PLCs over OPC UA and Modbus TCP. It also has presets, sequences, calculated tags and event scripts.

## About the project

UptimeHMI is an independent open-source project, started and maintained by Shubham Patayane. It is free to use under the AGPL.

## Safety

**UptimeHMI is not a safety system.** Do not use it for emergency stops or to protect people. Test every project before using it on a real machine. You are responsible for how you use it.

**You run this software at your own risk.** It can control real machines, and a wrong setting or a software fault can cause damage or injury. It comes without any warranty, as the [license](LICENSE) says.

## Try it on your PC

You need Windows 11, [uv](https://docs.astral.sh/uv/), Node.js 24.12 or later and pnpm 9. No PLC is needed: the demo plant has a simulated one.

![In the start window, the simulated PLC and the server are started. The browser opens, and after sign-in the hot water plant shows live values](docs/images/start.gif)

_The start window (`uv run uptimehmi-app`) with a server and a demo project that are set up already._

1. Install and build, once:

   ```powershell
   uv sync
   pnpm --dir frontend install
   pnpm --dir frontend build
   ```

2. Start the simulated PLC, and in a second terminal the server:

   ```powershell
   uv run uptimehmi-opc-demo --plant heating
   uv run uptimehmi-projects
   ```

3. Open `http://127.0.0.1:4188/projects`, choose **Control room** and select **Start** on **Hot water & heat pump**.
4. Select **Open** on that project, open **PLC connection** and select **Connect**. The screens fill with live values.

[Getting started](docs/guide/getting-started.md) has the same steps in more detail, and [Demo plant](docs/guide/demo-plants.md) gives a tour. Without accounts a server answers only on this PC.

### Commands

| Command                        | Starts                                                                          |
| ------------------------------ | ------------------------------------------------------------------------------- |
| `uv run uptimehmi-app`         | The desktop app: set up a server, connect a client PC, or start a simulated PLC |
| `uv run uptimehmi-projects`    | The server for all your projects, on `http://127.0.0.1:4188/projects`           |
| `uv run uptimehmi-station`     | One project by itself, with a built-in simulator, on `http://127.0.0.1:4178`    |
| `uv run uptimehmi-opc-demo`    | A simulated heating plant over OPC UA, on `opc.tcp://127.0.0.1:4848/uptimehmi`  |
| `uv run uptimehmi-modbus-demo` | A simulated tank over Modbus TCP, on `127.0.0.1`, port `5020`, unit `1`         |
| `uv run uptimehmi-hub`         | A read-only archive that stations can send samples to                           |

Over Modbus, UptimeHMI speaks TCP only; a serial (RTU) device needs a Modbus TCP gateway.

## Documentation

| You want to                     | Read                                                                                                      |
| ------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Set up a server and client PCs  | [Server and client PCs](docs/guide/server-and-clients.md), [Administration](docs/guide/administration.md) |
| Build screens and connect a PLC | [Screen designer](docs/guide/screen-designer.md), [PLC and automation](docs/guide/plc-and-automation.md)  |
| Operate a plant                 | [Operating the HMI](docs/guide/operating.md)                                                              |
| Fix a problem                   | [Troubleshooting](docs/guide/troubleshooting.md)                                                          |
| Add a widget or a theme         | [Add a widget or a theme](docs/frontend/WIDGETS.md)                                                       |
| Work on the code                | [Development](docs/reference/development.md), [frontend/README.md](frontend/README.md)                    |

Everything is listed on the [documentation home](docs/README.md).

## License and price

UptimeHMI is open source under the GNU Affero General Public License, version 3 or any later version (`AGPL-3.0-or-later`). The full text is in [LICENSE](LICENSE).

**Today it is free for everyone, companies included.** You may run, study, share and change it under the AGPL. If you pass a copy on, or let people use a changed copy over a network, you must offer them its source code.

**A commercial license is not offered at the moment.** One may come later for companies that want to use UptimeHMI on other terms than the AGPL, for example inside a closed product. What you received under the AGPL stays yours to use under the AGPL, and free of charge.

|                                                    |                                                                            |
| -------------------------------------------------- | -------------------------------------------------------------------------- |
| [How UptimeHMI is licensed](docs/LICENSE-NOTES.md) | What you may do, what it costs, and when you must share source             |
| [Commercial license](docs/COMMERCIAL-LICENSE.md)   | Not offered at the moment, and who a later one would be for                |
| [Your plant projects](docs/PROJECT-CONTENT.md)     | Screens, mappings and presets you build are yours, not covered by the AGPL |
| [Notices and additional terms](NOTICE)             | The name and logo terms, and the libraries and fonts we use                |

### If you change UptimeHMI

You, or your company, may change the source code and pass your version on, also to customers and for money. These rules apply to every copy and every changed version:

- **The license stays.** Your version stays under the AGPL, and the people who get it can get its source code. You may not put it under other license terms, and you keep the `LICENSE` and `NOTICE` files and the copyright notices.
- **The name and logo stay.** Keep the name UptimeHMI, which is the name of the software and of the project, and the UptimeHMI logo where the software shows them. Do not remove, replace or alter them, and do not add your own logo or brand to the software.
- **Say that you changed it.** State in plain text who changed it and when, and do not present your version as an official UptimeHMI release.

The exact wording is in [NOTICE](NOTICE). The name and logo belong to the project owner, Shubham Patayane. Only a written agreement with the owner can allow something else. A license to sell UptimeHMI under your own logo is not available today.

## Sponsors

UptimeHMI does not accept sponsorship yet. We may in the future, to help pay for development, testing hardware and hosting. Sponsoring will not give anyone ownership of the project, control over its direction or different license terms.

## Independence

UptimeHMI is an independent project. It is not affiliated with, sponsored by or endorsed by any PLC, HMI or SCADA vendor as of yet. Other product and company names belong to their owners and are used only to say what UptimeHMI works with.

## Contributing

Bug reports, documentation and code are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

**By opening a pull request you accept the contributor terms and agree to follow the contribution rules.** You keep the ownership of your work. You allow us to publish it under the AGPL and, if a commercial license is offered later, to sell it as part of that, without payment to you. If a company owns the work, it signs the [company terms](docs/COMPANY-CONTRIBUTOR-TERMS.md) once before the first pull request.
