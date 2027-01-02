# Operating the HMI

This page is for operators. It explains the panel layout, how to read and change values, how PLC writes are protected, and how to work with alarms, trends, presets, data logging, reports and the activity log. What you can change depends on your role; see the [permissions matrix](administration.md#permissions-matrix).

## Contents

- [The panel at a glance](#the-panel-at-a-glance)
- [Overview and operator screens](#overview-and-operator-screens)
- [Read values](#read-values)
- [Change values](#change-values)
- [PLC writes and locks](#plc-writes-and-locks)
- [Alarms](#alarms)
- [Trends](#trends)
- [Presets](#presets)
- [Data logging and reports](#data-logging-and-reports)
- [Activity log](#activity-log)
- [Tag monitor](#tag-monitor)
- [Related](#related)

## The panel at a glance

![Hot water plant overview with the side rail](../images/hot-water-overview.png)

**Side rail.** The rail on the left lists the pages you may open:

| Section     | Pages                                                                                                             |
| ----------- | ----------------------------------------------------------------------------------------------------------------- |
| Operations  | **Overview**, **Operator screens**, **Trends**, **Alarms**, **Data logging**, **Reports**, **Presets**            |
| Engineering | **Sequences**, **Logic**, **PLC connection**, **Tag monitor**, **Screen designer**, **Activity log**, **Project** |

**Screen designer** and **PLC connection** appear only for engineers and admins. **Data logging** is hidden for viewers. **Alarms** shows the number of active alarms in brackets. Your name and role sit at the foot of the rail, with **Sign out / Switch user** when the server uses named accounts.

You can change the rail, and each panel remembers its own choice:

- **Pin.** The pin at the top of the rail keeps it open. Unpin it and it hides when the mouse leaves; move the mouse to the left edge of the window to bring it back. The button at the left of the header does the same, which is handy on a touch panel.
- **Width.** Drag the right edge of the rail. Drag it all the way to the left for a floating bar with only the symbols; point at a symbol to see its name. Double-click the edge for the normal width.

**Header.** The header shows the project name, **Station connected** or **Station offline**, the number of connected panels and the station time. It also holds a **Control room** link (on a projects server), the theme picker (**Light**, **Dark**, **Slate**, **High contrast**, **Evergreen**, **UptimeHMI**), the language picker (EN, FR) and **Sign out**. The language setting translates the navigation and header labels; page content stays in English.

**Banners.** Banners under the page title warn you about conditions that affect commands:

| Banner                                                           | Meaning                                                                                                                         |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| **Disconnected · showing last known values. Commands disabled.** | The browser lost its connection to the station. Values are frozen and every control is disabled until the connection returns.   |
| Alarm banner                                                     | The most important active alarm (unacknowledged critical first). Select **View active alarms** to open **Alarms**.              |
| **Sequence running · …**                                         | A sequence owns the outputs. Manual writes are disabled until it ends.                                                          |
| PLC lock banner (padlock)                                        | A client PC runs this project's sequences, so manual PLC writes are blocked. See [PLC writes and locks](#plc-writes-and-locks). |

## Overview and operator screens

- **Overview** always shows the project's startup page.
- **Operator screens** shows every page as a tab above the screen. The house icon marks the startup page. Page links and buttons on the screen can also switch pages or open a page as a pop-up dialog.
- **Full screen** (on **Overview** and **Operator screens**) hides the rail and header and shows only the page tabs, connection state, theme and language. Press Esc or select **Exit full screen** to return.
- Engineers also see **Edit screens**, which opens the [Screen designer](screen-designer.md) on the same page.
- **Phones and tablets.** Pages set to **Reflow** rearrange themselves on narrow screens: two columns on a tablet, one on a phone, in reading order, with framed groups kept together and pipes and separators left out. Scroll down to see the rest of the page; nothing scrolls sideways. Other pages scale to the screen width as on a desktop. See [Responsive pages](screen-designer.md#responsive-pages).

Each browser tab with a live view counts as one panel. All panels of a project share one station, so a change made on one panel appears on every other panel.

## Read values

- A widget shows **No signal** when its value is unavailable: the PLC is disconnected, the reading is bad or overdue (no fresh reading for 3 s), or a calculated tag lacks an input. The drawing stays, faded. UptimeHMI never substitutes zero or a stale value.
- **Binding unavailable · choose another tag** means the widget is bound to a tag that no longer exists or has the wrong type. Ask an engineer to fix the binding.
- Cards show where a value comes from: **OPC UA**, **OPC UA demo** (the built-in demo PLC on port 4848), **Modbus**, **Simulator** or **Calc** (a calculated tag).
- A colour or blinking frame means the value crossed a limit the engineer configured, for example amber for high and blinking red for very high.

## Change values

You need the Operator role or higher, an online station and no running sequence. The panel shows a toast such as **Written to PLC · Tank setpoint** after a successful PLC write.

| Control               | How to use it                                                                                                                                                                                 |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Toggle**            | Select the switch to flip an on/off value.                                                                                                                                                    |
| **Setpoint**          | Type a value in the input and select **Apply**, or open the touch keypad. Compact setpoints show the value with a **Set** field and a check mark to apply.                                    |
| **Analog slider**     | Drag the slider. The value is written once, when you release it.                                                                                                                              |
| **Button**            | Depends on its action: **Momentary** writes on while pressed and off on release, **Toggle** flips a value, **Write value** writes a fixed value, **Go to page** and **Open dialog** navigate. |
| **Dropdown**          | Pick a named value from the list. It shows the name that matches the current value, or the value itself when none matches.                                                                    |
| **Segmented control** | Select one of the buttons in the row. The highlighted button is the current value.                                                                                                            |
| **Stepper**           | Select **−** or **+** to lower or raise the value by one step, stopping at the tag's range. Select the value to open the touch keypad.                                                        |
| **Number input**      | Type a value and press Enter or select the check mark. Esc puts back the current value. Values outside the range are refused before they are sent.                                            |
| **Preset picker**     | Choose a preset and select **Load**. Some pickers ask you to confirm first. See [Presets](#presets).                                                                                          |

### Touch keypad

Select the keypad icon (**Touch keypad**) next to a setpoint. The keypad shows the tag name, **Current** value and allowed **Range**.

- Keys: 0–9, decimal point, ± (sign), Backspace, **Clear**, **Cancel** and **Apply**.
- With a hardware keyboard: digits, `.` or `,` for the decimal point, `-` to change the sign, Backspace, Delete to clear, Enter to apply and Esc to cancel.
- **Apply** refuses empty input (**Enter a value**) and values outside the range (**Below minimum** or **Above maximum**). Entries are limited to 16 characters.

## PLC writes and locks

Controls that write to a real PLC carry a **PLC** mark. A padlock icon means the control is read-only for you.

A PLC write succeeds only when all of the following are true:

- Your role is Operator, Engineer or Admin.
- An engineer marked the tag **Allow writes from HMI**. Otherwise the station replies that the tag is read-only.
- If the mapping lists **Roles that may write**, your role is one of them.
- The OPC UA session is online and the tag has a valid reading. Writes are never queued; while disconnected the station replies **PLC not connected. Writes are never queued.**
- The value has the right type and lies inside the tag's minimum and maximum. Out-of-range values are rejected, never clamped.
- No sequence runs, on the server or on a client PC that hosts the project's sequences.
- The value you saw is still current. If another panel changed it first, you see **Tag changed on another panel. Check and retry.**

The station waits up to 3 seconds for the PLC. On a timeout you see **No reply within 3 s. Check the PLC value before retrying.** The PLC may still have applied the value. After a successful write the station reads the node back, so you always see the PLC's own value.

When a client PC hosts the project's sequences, PLC controls are disabled with a padlock and the reason appears as a banner and tooltip, for example **A sequence is running on PC-07; manual PLC writes are blocked until it stops**. Simulator tags stay writable.

In the window of the project's main PC you can keep working when the server is off, see [When the server is off](server-and-clients.md#when-the-server-is-off).

> **Warning**
> UptimeHMI is not a safety system. On-screen emergency stops and interlocks are demo signals. Keep machine safety, interlocks and hard-wired emergency stops in the PLC and the machine.

## Alarms

![Alarms page with active alarms and signal rules](../images/alarms.png)

The **Alarms** page has three parts:

1. **Active alarms**: each occurrence with severity, label, source, tag and raise time, plus **Acknowledge**. Acknowledging records who saw the alarm. It does not clear it. The first acknowledgement wins; a second panel sees **Alarm already acknowledged by** the first user.
2. **Signal rules**: every rule with its limits and live status: **Normal**, **Active**, **On-delay running**, **Awaiting sample**, **Shelved**, **Unavailable** or **Disabled**.
3. **Recent alarm history**: ended occurrences with the reason, for example **Returned to normal**, **Shelved** or **Rule disabled**.

An alarm ends only when its signal returns past the reset point. A missing reading never clears an alarm: the occurrence stays active with **Signal unavailable · holding active**.

### Shelve an alarm

Shelving suppresses a rule temporarily, for example during maintenance.

1. Select **Shelve** on the rule.
2. Choose a duration: **15 min**, **1 h**, **8 h** or **Until unshelved**.
3. Enter a **Reason** (required, up to 120 characters) and select **Shelve**.

A shelved rule neither raises nor notifies, and shelving ends its active occurrence. The rule shows who shelved it, until when and why. Select **Unshelve** to restore it early. When a shelve expires, the activity log records **Shelve expired**.

### Alarm list widget

Screens can also contain an **Alarm list** widget. It shows active alarms with an **All** or **Unacked** filter, **Ack** per row and **Ack all**. A long alarm name takes a second line. When more alarms are active than fit, it shows **+N more**.

Acknowledging and shelving need the Operator role or higher. Engineers create and edit rules; see [Alarms and notifications](alarms-and-notifications.md).

## Trends

![Trends page with several pens](../images/trends.png)

1. Open **Trends** and choose a time window: **1 min**, **5 min**, **15 min** or **60 min**.
2. Select tags in the **Tags** list beside the chart. They are grouped by source and show their last value; type in **Find a tag** to shorten the list. You can plot up to 8 numeric tags at once.
3. Read values with the crosshair: move the pointer over the chart to see the time and every pen's value.

| To | Do this |
| --- | --- |
| Zoom into a period | Drag across the chart, or scroll the mouse wheel at the cursor. |
| Pan a zoomed chart | Shift-drag, or use the left and right arrow buttons. |
| Return to the full window | Select **Reset zoom**. |
| Compare signals with different units | Tick **Normalise 0–100%**. Each pen is scaled to its own range. |
| Hide a pen without removing it | Select the eye in its row of the **Tags** list. |
| Look at the past | Pick a time in **Ending at** and select **Query**. **Go live** returns to live data. |
| Export | Select **Simulator CSV** or the OPC UA CSV button. Each CSV holds all tags from that one source. |

Gaps in a line are unavailable readings. The station records samples at 1 Hz and keeps 7 days of history.

## Presets

A preset is a set of values saved under a name. A preset sets the simulated skid's level target and pump speed, writes a set of values to PLC tags, or both. While every preset is a simulator preset, a **SIMULATOR** badge in the header says so.

- The table has one preset per row and one setting per column, so you can compare them. With more than five settings, or on a narrow screen, each preset lists its own settings instead.
- Select **Apply** (simulator preset) or **Load** (preset with PLC values) to use a preset (Operator role or higher). A **Preset picker** on an operator screen does the same.
- Loading checks every PLC value first with the same [write checks](#plc-writes-and-locks) as a manual write: role, no running sequence or PLC lock, writable tag, online PLC with a valid reading, type and range. If any value is refused, nothing is written and you see **… not loaded:** with the reason.
- The values are then written one by one. If the PLC refuses some, the rest are still written and you see how many failed, for example **Eco: 1 of 4 PLC writes failed**. Check the values before retrying.
- Each write appears in **Activity log** as a **PLC write** naming the preset (`preset:Eco`), followed by one **Loaded preset** entry with the count written.
- Engineers save the current target and speed under a name with **Save current settings** → **Save as preset**. With OPC UA tags marked **Allow writes from HMI**, they also select **New PLC preset** or the pencil of a preset, add tags with **Add tag** and enter a value for each. Engineers remove presets. A project holds up to 32 presets.

## Data logging and reports

- **Data logging** records chosen signals at up to 10 Hz to CSV or SQLite files on your own PC. It runs inside the UptimeHMI client app. See [Data logging](data-and-reports.md#data-logging).
- **Reports** produces shift, daily and weekly summaries you can view, print to PDF or download as CSV. Any signed-in user can run reports. See [Reports](data-and-reports.md#reports).

## Activity log

**Activity log** lists recent actions with time, user, action and detail: writes and rejected writes, acknowledgements, shelving, publishes, sequence runs, notifications and script messages. A standalone station also records sign-ins and sign-outs. Filter by user or action, or type in **Find in activity**, and select **Export CSV** to download the filtered list. The page lists the 100 most recent entries; the station keeps every entry. An administrator can select **Check integrity** to confirm the log is intact, or see the first broken entry if it is not.

## Tag monitor

**Tag monitor** lists every tag with its live value:

- **OPC UA**: each mapped PLC tag with its NodeId, live quality and whether HMI writes are allowed. A bad or stale reading shows the status or **Stale** instead of a value. Writable tags have an inline control.
- **Modbus**: each Modbus tag with its table and address. Writable tags have an inline control.
- **Simulator**: the built-in skid tags. Manual controls here affect the simulator only.
- **Calc**: calculated tags, read-only.

## Related

- [Alarms and notifications](alarms-and-notifications.md)
- [Data and reports](data-and-reports.md)
- [Administration](administration.md)
- [Troubleshooting](troubleshooting.md)
- [Glossary](glossary.md)
