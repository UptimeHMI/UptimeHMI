# UptimeHMI documentation

UptimeHMI is an HMI in the browser for PLCs with OPC UA or Modbus TCP. One server runs all your projects, and a client PC beside a machine can carry on when the server is off: see [Server and client PCs](guide/server-and-clients.md). This is the documentation home: pick the reading path for your role, or jump to any page from the full table of contents below. New to UptimeHMI? Start with [Getting started](guide/getting-started.md).

> **Note**
> UptimeHMI runs on Windows only for now. macOS and Linux support will follow; see the [roadmap](ROADMAP.md).

## Reading paths

| You are                                                 | Read in this order                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Operator**: you run the plant from a panel            | [Operating the HMI](guide/operating.md) → [Alarms](guide/operating.md#alarms) → [Trends](guide/operating.md#trends) → [Troubleshooting](guide/troubleshooting.md)                                                                                                                                                                                |
| **Engineer**: you build screens and connect PLCs        | [Getting started](guide/getting-started.md) → [Demo plant](guide/demo-plants.md) → [Screen designer](guide/screen-designer.md) → [PLC and automation](guide/plc-and-automation.md) → [Alarms and notifications](guide/alarms-and-notifications.md) → [Data and reports](guide/data-and-reports.md) → [Custom graphics](guide/custom-graphics.md) |
| **Administrator**: you install servers and manage users | [Getting started](guide/getting-started.md) → [Administration](guide/administration.md) → [Server and client PCs](guide/server-and-clients.md) → [Security](reference/security.md) → [Configuration](reference/configuration.md) → [Packaging](reference/packaging.md)                                                                                                                                  |
| **Developer**: you change UptimeHMI itself              | [Architecture](reference/architecture.md) → [Development](reference/development.md) → [Project schema](reference/project-schema.md) → [API](reference/api.md)                                                                                                                                                                                    |

## Table of contents

### User guide

| Page                                                          | What it covers                                                                                                             |
| ------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| [Getting started](guide/getting-started.md)                   | Install, the three ways to run UptimeHMI, the demo plant in five minutes                                                   |
| [Operating the HMI](guide/operating.md)                       | Panel layout, controls and touch keypad, PLC write checks, alarms, trends, presets, activity log                           |
| [Screen designer](guide/screen-designer.md)                   | Pages, widgets, appearance, colour limits, expressions, layers, templates, components, saving                              |
| [Custom graphics](guide/custom-graphics.md)                   | Images, cameras, SVG drawings with bindings, sandboxed plugin widgets                                                      |
| [PLC and automation](guide/plc-and-automation.md)             | OPC UA connection and mapping, HMI writes, certificate trust, sequences, calculated tags, event scripts |
| [Server and client PCs](guide/server-and-clients.md)          | A main PC beside the machine, server off, server takeover, tags shared between projects                                    |
| [Alarms and notifications](guide/alarms-and-notifications.md) | Alarm rules, acknowledgement, shelving, email and webhook notifications                                                    |
| [Data and reports](guide/data-and-reports.md)                 | Built-in history, data logging to CSV and SQLite, scheduled and on-demand reports                                          |
| [Administration](guide/administration.md)                     | Server and client setup, accounts, permissions matrix, projects, HTTPS, backups, file locations                            |
| [Demo plant](guide/demo-plants.md)                            | Every node, screen, alarm, script, sequence and report of the demo plant                                                   |
| [Troubleshooting](guide/troubleshooting.md)                   | Symptoms, causes and fixes                                                                                                 |
| [Glossary](guide/glossary.md)                                 | Terms used in the interface and the documentation                                                                          |

### Reference

| Page                                          | What it covers                                                 |
| --------------------------------------------- | -------------------------------------------------------------- |
| [Architecture](reference/architecture.md)     | Components, processes, data flow and storage                   |
| [Configuration](reference/configuration.md)   | Entry points, environment variables, settings files and ports  |
| [API](reference/api.md)                       | HTTP endpoints, commands and the live stream                   |
| [Project schema](reference/project-schema.md) | The project JSON format and all limits                         |
| [Security](reference/security.md)             | Threat model, authentication, TLS, OPC UA security, sandboxing |
| [Packaging](reference/packaging.md)           | Building the Windows executable                                |
| [Development](reference/development.md)       | Repository layout, dev servers, tests and extension points     |

### Project

| Page                                          | What it covers                                                            |
| --------------------------------------------- | ------------------------------------------------------------------------- |
| [Roadmap](ROADMAP.md)                         | What works today and what comes next                                      |
| [How UptimeHMI is licensed](LICENSE-NOTES.md) | Free under the AGPL, and when you must share source                       |
| [Commercial license](COMMERCIAL-LICENSE.md)   | Not offered at the moment, and who a later one would be for               |
| [Your plant projects](PROJECT-CONTENT.md)     | What you build with UptimeHMI is yours                                    |
| [Contributing](../CONTRIBUTING.md)            | Rules you accept by opening a pull request                                |

## Screenshots

|                                                      |                                         |
| ---------------------------------------------------- | --------------------------------------- |
| ![System map](images/system-map.png)                 | ![Server off](images/server-off.png)    |
| System map of a server                               | The main PC while the server is off     |
| ![Hot water overview](images/hot-water-overview.png) | ![Screen designer](images/designer.png) |
| Hot water plant overview                             | Screen designer                         |
| ![Control room](images/control-room.png)             | ![Alarms](images/alarms.png)            |
| Control room                                         | Alarms                                  |
| ![Dashboard](images/hot-water-dashboard.png)         | ![Plant controls](images/hot-water-controls.png) |
| Dashboard of the demo plant                          | Controls that write to the PLC          |
| ![Reports](images/reports.png)                       | ![Trends](images/trends.png)            |
| Reports                                              | Multi-pen trends                        |
| ![Plant board](images/hot-water-board.png)           |                                         |
| Plant board in the Evergreen theme                   |                                         |

## Conventions

- Interface labels appear in **bold**, exactly as on screen.
- Commands are for PowerShell and run from the repository root.
- `> **Note**` marks useful context; `> **Warning**` marks something that can lose data or affect equipment.

## Related

- [Project README](../README.md)
- [Getting started](guide/getting-started.md)
- [Troubleshooting](guide/troubleshooting.md)
