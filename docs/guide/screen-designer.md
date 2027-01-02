# Screen designer

The screen designer is where engineers build the operator screens of a project: pages, layers, a shared template, reusable components, pop-up dialogs and widgets bound to live tags. This page walks through the editor, lists every widget, and explains appearance, colour limits, value maps, expressions, validation and publishing.

You need the Engineer or Admin role. Open **Screen designer** in the side rail, or select **Edit screens** on **Operator screens**.

## Contents

- [Editor layout](#editor-layout)
- [Pages](#pages)
- [Responsive pages](#responsive-pages)
- [Add and arrange widgets](#add-and-arrange-widgets)
- [Widget catalog](#widget-catalog)
- [Bind a widget to a tag](#bind-a-widget-to-a-tag)
- [Widget properties](#widget-properties)
- [Look](#look)
- [Colour limits](#colour-limits)
- [Status cards](#status-cards)
- [Bar charts](#bar-charts)
- [Value maps and expressions](#value-maps-and-expressions)
- [Buttons, page links and dialogs](#buttons-page-links-and-dialogs)
- [Input controls](#input-controls)
- [Layers](#layers)
- [Template](#template)
- [Components and faceplates](#components-and-faceplates)
- [Validation, saving and undo](#validation-saving-and-undo)
- [Preview and operator view](#preview-and-operator-view)
- [Translations](#translations)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Limits](#limits)
- [Related](#related)

## Editor layout

![Screen designer with the screen tree, canvas and inspector](../images/designer.png)

| Area               | What it holds                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Toolbar            | **Hide screen tree** / **Show screen tree**, page tabs (the house icon marks the startup page), **Add page**, zoom (**Zoom out**, percentage, **Zoom in**, **Fit**), **Edit** / **Preview**, the **Desktop** / **Tablet** / **Phone** preview buttons, **Undo** / **Redo**, the save status, **Discard changes**, **Open in its own window**, **Operator view**, the issues button when there are issues, **Save** and **Hide properties** / **Show properties**. |
| Screen tree (left) | Sections for **Template**, **Pages**, **Components**, **Dialogs** (pages opened as pop-ups), **Layers** and **Widgets**. Press `/` to search the widget list.                                                                                                                                                                                                                                             |
| Canvas (centre)    | The page, with [room around it](#room-around-the-page) to park widgets. Canvas tools: **Add widget…**, **Draw pipe** and the alignment tools. Right-click for the context menu.                                                                                                                                                                                                                           |
| Inspector (right)  | Properties of the selected widget, or of the page when nothing is selected. Switch between **Widget** and **Page** at the top.                                                                                                                                                                                                                                                                            |
| Status bar         | Pointer position, selection, **No issues** or the number of issues, widget count (for example 18/120), how many widgets are off the page, screen size and zoom.                                                                                                                                                                                                                                                                                  |

When you open the designer, a window says that controls are disabled here and that **Save** publishes to every panel. Select **Start editing** to accept it; it comes back after you reload the page or sign in again. Controls on the canvas do not operate while you design. Use [Operator view](#preview-and-operator-view) to try them after saving.

### Design in its own window

Select **Open in its own window** in the toolbar to move the designer to a separate window without the side menu, for example on a second screen. **Full screen** in that window fills the screen; press Esc to leave it. The first window goes back to **Operator screens** and shows each change once you save it. Save or discard your changes before you open the window, because a draft stays in the window it was made in.

To design on another computer, open the project there with `#designer-window` at the end of its address, for example `http://<server>:4188/projects/<project>/#designer-window`, and sign in as an engineer or administrator. Let one person edit at a time: if someone else saves first, you have to discard your draft.

In the desktop app, the button opens the designer in your web browser instead, where you may have to sign in.

## Pages

A project holds up to 32 pages. The first page is the startup page, which panels open first and which **Overview** always shows.

Select a page tab, then click an empty spot on the canvas to show the **Page** inspector:

- **Page name** (up to 32 characters).
- **Template**: **Show the shared template on this page**, **Edit template**, or **Create template from header preset** when the project has no template yet.
- **Project fonts**: **Screen font** is **Inter** (default), **System UI**, **Geist Mono**, **Roboto Condensed**, **Roboto**, **IBM Plex Sans**, **Space Grotesk**, **Barlow** or **JetBrains Mono**. **Numbers** sets the font of values (readings, tiles, tables, gauges and bar charts) to one of the same fonts, or **Same as the screen font** (default). Both apply to every page, and each list shows the font names in their own face. All fonts ship with the app (latin characters, SIL Open Font License), so panels without internet render them too.
- **Project theme**: see [Project theme](#project-theme). Applies to every page.
- **Screen size**: **Preset**, **Width** (320–3840 px), **Height** (240–8000 px), **Viewport** and **Scaling**. Scaling is **Fit width**, **Fit screen**, **Actual size** or **Reflow** (see [Responsive pages](#responsive-pages)).
- **Page actions**: **Earlier** and **Later** reorder pages, **Make startup page** moves the page to the front (the startup page is also the Overview), **Duplicate page** copies widgets and bindings, **Remove page** deletes it.

The size is the one you draw at: shrinking it pulls widgets inside. To see a page on a tablet or phone, use the preview buttons in the toolbar; they never change the page. New pages are 1280×800 with **Reflow** and show the template.

## Responsive pages

A page with **Scaling** set to **Reflow**, as new pages have, works on laptops, tablets and phones without a second page. You keep designing on the desktop canvas; narrow screens rearrange the widgets on their own:

| Screen width                                  | Layout                                                                                                                        |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| 1024 px and wider, or at least the page width | The page scales to show the whole screen, like **Fit screen**. A page much taller than the screen fits the width and scrolls. |
| 600–1023 px (tablet)                          | Widgets stack in two columns.                                                                                                 |
| Below 600 px (phone)                          | Widgets stack in one column.                                                                                                  |

How the stacked layout is built:

- **Order.** Widgets follow reading order: top to bottom, then left to right. Widgets whose vertical centres line up form one row, so a column of cards beside a tall drawing follows the drawing.
- **Area frames** that contain widgets become groups: the frame keeps its title and border, and its widgets stack inside it in the same order. A frame with nothing inside is left out.
- **Drawings.** Widgets joined by pipes stay together as one picture, scaled to the width of the screen, with the labels that lie among them. On a phone, pinch to look closer. A pipe that joins nothing is left out.
- **Hidden.** Separators are left out, and so are widgets [beside the page](#room-around-the-page). Hidden layers stay hidden.
- **Full width.** Diagrams, SVG drawings, images, cameras and embedded pages keep their proportions across the full width, up to 1.5 times their designed height. Trends, bar charts, tables and alarm lists take the full width at 180–360 px high. Widgets wider than 60% of the page also take the full width on a tablet.
- **Small controls.** Page links, buttons, clocks and pilot lights up to 220 × 80 px sit two to a row on a phone and four on a tablet. Ones drawn in one row or column, such as a list of lamps, stay together.
- **Height.** Cards side by side get the same height. Other widgets keep their designed height, at least 44 px so they stay easy to tap, and at most 360 px.
- **Template.** The template's top half stacks above the page and its bottom half below it, with the same rules.

**Per-widget options.** On a reflow page (and in the template), a widget has these options:

- **Full width** (in **Look**): the widget takes the whole width on a tablet too.
- **Hide on tablet**, **Hide on phone** (in **Show or hide**): leave the widget out on that screen, for example a decorative image or a second copy of a value.

**Check the result.** **Tablet** (768 px) and **Phone** (390 px) in the toolbar switch to **Preview** at that width, read-only. A page that only shrinks there shows **Rearrange it for small screens**, which sets it to **Reflow**. Select **Edit** to return to the desktop canvas.

![A plant screen previewed at the width of a phone](../images/designer-phone.png)

Use **Fit screen** for a page that must look exactly as drawn on every screen. Pop-up dialogs follow their page's scaling inside the dialog window.

## Add and arrange widgets

![The Add widget dialog with its groups and search box](../images/designer-widgets.png)

**Add a widget** in any of these ways:

- Select **Add widget…** on the canvas toolbar or in the context menu. The dialog groups widgets by category (**All**, P&ID, Schematic, Instruments, Controls, Charts, Custom, Components) and has a search box.
- Drag a widget from the widget palette onto the canvas.

**Select and move:**

- Click to select. Shift-click or Ctrl-click to add to the selection. Drag on empty canvas for a marquee selection.
- Drag to move. Widgets snap to a 10 px grid and show alignment guides. Hold Alt for free placement without guides.
- Arrow keys nudge the selection by 10 px; Shift+arrow nudges by 1 px.
- The **Position and size** section of the inspector sets **X**, **Y**, **Width** and **Height**, the **Layer**, **To front** / **To back**, **Duplicate** and **Remove**.
- Every built-in widget has a card for its palette title, default size and tag rule. Simple inspector fields such as button action, clock format, page target, fit, trend window and Badge caption come from that card. Diagrams, tables, SVG markup, cameras, pipe colour and custom plugins keep their own inspector sections for nested data. A broken widget shows a placeholder; the rest of the screen stays live.

### Room around the page

You can put widgets beside the page while you arrange a screen, up to 1000 px from each edge.

- Drag a widget off the page. Hold the pointer at the edge of the canvas and it scrolls along. You can also use the arrow keys, or type a negative **X** or **Y**.
- Widgets beside the page look faded, and the status bar counts them, for example **2 off page**. They are saved with the project.
- Operators do not see them. Of a widget that hangs over the edge they see the part on the page.
- Scroll to look around. **Fit** brings the whole page back into view.
- When you change the screen size, widgets on the page stay on it and widgets beside it stay beside it.

**Align several widgets:** select two or more and use **Align left**, **Align centers**, **Align right**, **Align top**, **Align middles** or **Align bottom**. With three or more, **Distribute horizontally** and **Distribute vertically** are available. **Match width** and **Match height** copy the size of the primary selection.

**Draw a pipe:** select **Draw pipe**, click to place points (segments snap to 90°; hold Alt for free angles), then double-click or press Enter to finish. Press Esc to cancel. A pipe has 2–32 points and a width of 2–24 px.

**Change a pipe:** select it, and its points get handles.

- **Move a point:** drag it. It lines up with the points beside it, so segments stay straight; hold Alt for free placement.
- **Add a bend:** drag the small + in the middle of a segment.
- **Remove a point:** double-click it, or drag it onto the point beside it. Two points always stay.
- **With the keyboard:** press Tab to reach a point, move it with the arrow keys (Shift for 1 px) and remove it with Delete.

**Width (px)**, **Color**, **Direction arrows** and **Reverse flow** are in the inspector. Dragging the pipe itself moves all of it, and Ctrl+Z undoes each change.

**Context menu:** **Duplicate**, **Copy**, **Make component**, **Edit component**, **Delete**, **Add widget…**, **Draw pipe**, **Paste** and **Select all**.

## Widget catalog

The **Data** column says what a widget can bind to. "Writable" means the tag must allow writes: a writable simulator tag, or an OPC UA tag marked **Allow writes from HMI**.

| Group       | Widget                                                                                                                                                                                     | Data                       | Notes                                                                                                                                                            |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P&ID        | **Diagram**                                                                                                                                                                                | none                       | Self-contained mini P&ID with up to 10 symbols and 16 pipes.                                                                                                     |
| P&ID        | **Tank**, **Silo**, **Vessel**, **Sight glass**                                                                                                                                            | number                     | Fill level drawn from the tag's range.                                                                                                                           |
| P&ID        | **Valve**, **Heater**, **Blower**, **Pump**, **Motor**, **Mixer**, **Compressor**, **Heat exchanger**, **Filter**, **Check valve**, **Sensor**                                             | number or on/off           | Symbol shows the running or open state.                                                                                                                          |
| P&ID        | **Pipe**                                                                                                                                                                                   | number or on/off           | Animates flow while the bound value is on or above zero. **Direction arrows** adds an arrow to every long run.                                                   |
| P&ID        | **Control valve**                                                                                                                                                                          | number                     | Valve position.                                                                                                                                                  |
| P&ID        | **Label**                                                                                                                                                                                  | none                       | Static text, or a live [expression](#value-maps-and-expressions). Set **Text** in **Look** to **L** or **XL** for a page title.                            |
| P&ID        | **Area frame**                                                                                                                                                                             | none                       | Frame that groups part of the drawing.                                                                                                                           |
| P&ID        | **Image**                                                                                                                                                                                  | none                       | Upload PNG, JPEG, SVG or WebP under 150 KB, or enter an `http(s)` or `/path` URL.                                                                                |
| P&ID        | **Separator**                                                                                                                                                                              | none                       | Horizontal or vertical rule.                                                                                                                                     |
| P&ID        | **Embedded page**                                                                                                                                                                          | none                       | Shows another page inside this one.                                                                                                                              |
| Schematic   | **Buffer tank**, **Hopper**                                                                                                                                                                | number                     | Thin line drawing with the reading inside. It fills to the level; a buffer tank or hopper on a temperature tag (°C, °F or K) shows warm and cold layers instead. |
| Schematic   | **Heat pump**, **Radiator**, **Plate heat exchanger**, **Agitator**, **Inline pump**, **Gas compressor**, **Fan**, **Drive motor**, **Shut-off valve**, **Non-return valve**, **Strainer** | number or on/off           | Thin line drawing. Only the moving or heated part takes a colour while it runs.                                                                                  |
| Schematic   | **Modulating valve**                                                                                                                                                                       | number                     | Fills with its opening.                                                                                                                                          |
| Instruments | **Gauge**, **Radial gauge**, **Bar**, **Progress bar**                                                                                                                                     | number                     | A radial gauge can draw a **Full ring** donut.                                                                                                                   |
| Instruments | **Reading**                                                                                                                                                                                | number                     | Optional unit, sparkline, value map or expression. The **Tile** style makes a stat tile, the **Status** style a status card.                                     |
| Instruments | **Indicator**, **Pilot light**, **Alarm**                                                                                                                                                  | on/off                     | An indicator can use the **Pill** or **Status** style.                                                                                                           |
| Instruments | **Camera**                                                                                                                                                                                 | none                       | MJPEG stream or snapshot URL; see [Custom graphics](custom-graphics.md#camera).                                                                                  |
| Instruments | **Clock**                                                                                                                                                                                  | none                       | **24-hour**, **12-hour** or **Date and time**.                                                                                                                   |
| Instruments | **Badge**                                                                                                                                                                                  | none                       | Short caption chip. **Caption** can follow a tag, expression or role.                                                                                            |
| Instruments | **Alarm list**                                                                                                                                                                             | none                       | Active alarms with **Ack** and **Ack all**; shows 1–50 rows.                                                                                                     |
| Controls    | **Toggle**                                                                                                                                                                                 | on/off, writable           |                                                                                                                                                                  |
| Controls    | **Setpoint**                                                                                                                                                                               | number, writable           | Input, **Apply** and touch keypad.                                                                                                                               |
| Controls    | **Analog slider**                                                                                                                                                                          | number, writable           | Writes once on release.                                                                                                                                          |
| Controls    | **Button**                                                                                                                                                                                 | depends on action          | **Filled** or outline, with an optional icon. See [Buttons, page links and dialogs](#buttons-page-links-and-dialogs).                                            |
| Controls    | **Dropdown**                                                                                                                                                                               | number or on/off, writable | Writes the chosen option. See [Input controls](#input-controls).                                                                                                 |
| Controls    | **Segmented control**                                                                                                                                                                      | number or on/off, writable | One button per option; the current one is filled with the accent.                                                                                                |
| Controls    | **Stepper**                                                                                                                                                                                | number, writable           | **−** and **+** by **Step**, kept in the tag's range; the value opens the touch keypad.                                                                          |
| Controls    | **Number input**                                                                                                                                                                           | number, writable           | Type a value and apply; the tag's range is checked before sending.                                                                                               |
| Controls    | **Preset picker**                                                                                                                                                                          | none                       | A preset list and **Load**. See [Input controls](#input-controls).                                                                                               |
| Controls    | **Page link**                                                                                                                                                                              | none                       | Opens a page, or the page as a pop-up dialog.                                                                                                                    |
| Charts      | **Trend**                                                                                                                                                                                  | number                     | Window of 1, 5, 15 or 60 minutes.                                                                                                                                |
| Charts      | **Data table**                                                                                                                                                                             | none                       | Chosen tags (or all), with an optional filter; up to 32 columns.                                                                                                 |
| Charts      | **Bar chart**                                                                                                                                                                              | none                       | Up to 12 numeric tags as vertical bars on one scale; see [Bar charts](#bar-charts).                                                                              |
| Calm        | **Big figure**, **Zone bar**, **Meter card** | One number, plus a target or a running signal | Large light numbers for screens read from a distance. Set **Limits** and the card turns amber or red, and says **Low** or **High**, when the value leaves them. |
| Board       | **Main reading**, **Vessel**, **Equipment**, **Rows** | One number, plus setpoints, states or further readings. **Rows** takes up to four tags | Tall numbers and filled shapes for a plant overview. **Limits** work as in the Calm widgets. The buttons and switches write to the PLC, so they need a writable tag and a role that may write. |
| Custom      | **SVG drawing**                                                                                                                                                                            | per binding                | Your own SVG with live bindings; see [Custom graphics](custom-graphics.md#svg-drawings).                                                                         |
| Custom      | **Custom plugin**                                                                                                                                                                          | optional, any              | Sandboxed JavaScript widget; see [Custom graphics](custom-graphics.md#custom-plugin-widgets).                                                                    |
| Components  | Your components                                                                                                                                                                            | per parameter              | See [Components and faceplates](#components-and-faceplates).                                                                                                     |

## Bind a widget to a tag

1. Select the widget.
2. In **Tag and options**, open **Tag binding**. Tags are grouped as **Simulator**, **OPC UA · PLC writes**, **OPC UA · Read only** and **Calc · Read only**. The list shows only tags of a type the widget accepts.
3. Controls bound to a PLC tag show **HMI writes go to the PLC** as a reminder.

To change the kind of a widget while keeping its position and binding, use **Type** in the **Name and type** section. **Label** (up to 48 characters) sets the caption.

**Label binding** can fill that caption from a tag, a short expression, or the signed-in role (`viewer`, `operator`, `engineer`, `admin`). A card field marked bindable, such as Badge **Caption**, has the same binding controls. An SDK widget field marked bindable, such as Fill meter **Caption**, has those controls too. The widget's own tag binding stays as it is. Bindings use UptimeHMI names: `{ "from": "tag", "tag": "level" }`, `{ "from": "expr", "expr": "level" }`, or `{ "from": "role", "role": "operator" }`. Bindings apply in the designer preview and on the operator screens.

## Widget properties

The inspector shows only the sections that fit the selected widget. A text, for example, has no **Live data** or **Alarms**.

| Section        | What it holds                                                                                                                                                                                     |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Live data**  | What the tag reads now, the last 5 minutes, its source, its quality and when it last changed                                                                                                      |
| **Click action**    | What a click on the widget opens: a page, a pop-up, or the trend of its tag (numeric tags). Buttons and page links have their own action in **Tag and options**; other controls keep their own click   |
| **Show or hide** | **Always**, **While on** or **While off** for a chosen on/off tag, and **Hide on tablet** / **Hide on phone** on a [reflow page](#responsive-pages). While the tag has no signal the widget is hidden |
| **Access**     | For controls: **Ask before writing**, the **Roles** that may use it, and an **Allowed range** inside the tag's own                                                                                 |
| **Alarms**     | The alarm rules on the tag, with **Add alarm** and an edit button. Rules belong to the project and are published at once, not with **Save**                                                        |
| **Notes**      | A remark for other engineers, up to 200 characters. Operators do not see it                                                                                                                       |

The designer always shows every widget; **Preview** and the operator screens follow **Show or hide**. A momentary button cannot ask before writing, because it works only while it is held.

> **Access** limits this one control on the screen. The station does not check it: another control, or another program, can still write the tag. To limit a tag everywhere, set **Roles that may write** and its minimum and maximum in **PLC connection**, which the station enforces.

## Look

The **Look** section styles the selected widget. Options that do not apply to a widget kind are hidden.

| Setting      | Options                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Style**    | **Card**, **Compact** or **Bare**. A slim row grows to fit when you choose **Card**, and shrinks back afterwards. Available for toggles, buttons, setpoints, sliders, the [input controls](#input-controls), readings, indicators, pilot lights, progress bars, bars, alarms, radial gauges and page links. Readings also offer **Tile**: a tinted icon square, an upper-case caption and a large value with its unit. Indicators also offer **Pill**: a rounded status badge, tinted in the accent colour when on and muted when off. Readings and indicators offer **Status**: a card with the label and a status dot on top, a state line and a large value; see [Status cards](#status-cards). New toggles, buttons, setpoints, sliders, input controls, indicators, pilot lights and progress bars start compact. |
| **Size**     | **S**, **M**, **L**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| **Label**    | **Top**, **Bottom** (cards only) or **Hidden**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| **Font**     | **Project font** or one of the bundled fonts: **Inter**, **Geist Mono**, **Roboto Condensed**, **Roboto**, **IBM Plex Sans**, **Space Grotesk**, **Barlow**, **JetBrains Mono**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| **Format**   | **Number** or **Duration**. Duration reads the value as seconds and shows `m:ss` below an hour and `h:mm` from an hour up, so 134 shows `2:14`; the unit is left out. Valued widgets and bar charts.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| **Value**    | Value text size: **Auto**, **S**, **M**, **L**, **XL**. Shown as **Text** for labels.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| **Icon**     | **Widget default** or one of 20 icons (droplet, flame, thermometer, gauge, zap, box, layers, timer, coffee, fan, package, activity, wind, power, alert triangle, check circle, clock, CPU, battery, settings). Shown in card headers, reading tiles and before a button's label.                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **On / Off** | Two text boxes, up to 24 characters each, replacing **On** and **Off** on toggles, indicators and pilot lights (the state line of a status card). Empty keeps **On** and **Off**.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| **Align**    | **Start**, **Centre**, **End** (cards)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| **Decimals** | **Automatic** or 0–6                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| Colours      | **Accent**, **Fill**, **Border**, **Text**. Select × to follow the theme again.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| **Radius**   | Corner radius 0–40 px                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Checkboxes   | **Unit**, **Sparkline** (reading cards; last 5 minutes), **On/Off text** (compact or bare toggles, indicators, pilot lights and alarms), **Full ring** (radial gauges: a donut with the value and unit in the centre and the label under it), **Filled** (buttons: solid accent background instead of an outline; not for page-opening buttons), **No background**                                                                                                                                                                                                                                                                                                                                                                      |

**Automatic decimals:** whole numbers show no decimals. Otherwise the tag's display range decides: a span of 10 or more shows 1 decimal, a span of 1 or more shows 2, smaller spans show 3. A widget's **Decimals** setting overrides the tag's own decimals.

### Project theme

**Project theme** in the **Page** inspector sets the look of every page at once:

| Setting    | Options                                                                                                                                                                                      |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Preset** | **Default**, **Warm**, **Slate**, **Dark industrial** or **Dark orange** (near-black page, slightly lighter cards, orange accent). Shows **Custom** after you change a colour or the radius. |
| Colours    | **Accent** (buttons, bars, gauges), **Page** (screen background), **Cards** (widget surfaces) and **Text**. Select × to follow the app theme again.                                          |
| **Radius** | Default corner radius for widgets, 0–40 px                                                                                                                                                   |

Muted text, borders and pipe greys are mixed from the theme's text and card colours, and a dark page also switches to brighter status greens and reds and dark form controls, so dark themes stay readable. A widget's own colours and radius in **Look** win over the project theme. The theme applies in the designer canvas, preview, live view and pop-up dialogs. **Default** follows the app theme and is not stored in the project.

### App themes

An app theme colours the whole app: menus, panels and screens. Several come with UptimeHMI, among them **Evergreen**, a dark green theme made for the **Board** widgets. An engineer makes one more on the **Project** page, under **Themes**:

1. Select **New theme**. It starts with the colours you see now; **Copy colours from** starts from another theme.
2. Name it and change the colours. The preview follows each change, and **Hard to read** lists text without enough contrast.
3. Select **Save theme**. This panel switches to it, and every panel of the project finds it in the theme menu.

**Export** saves a theme as a file and **Import theme** opens one, so themes can move between projects. A project holds up to 16. Removing a theme returns the panels that use it to **Light**. Themes cannot be saved while a sequence runs.

## Colour limits

Colour limits change a widget's colour when its value crosses a threshold, for example amber at 80 °C and blinking red at 95 °C.

1. In **Colour limits**, select **+ Add limit**.
2. Choose an operator (`>=`, `>`, `<=`, `<`, `==`) and a value.
3. Pick a colour, or a quick colour: **Red**, **Amber**, **Green**, **Blue** or **Purple**.
4. Tick **Blink** for urgent states.
5. Tick **Fill** to paint the whole widget in the colour instead of tinting its accent. Text on a filled widget turns white or black, whichever reads better on the colour.

Limits are checked from top to bottom and the first match wins, so put the most severe limit first. A widget holds up to 8 limits. Limits compare numbers, and on/off values compare as 1 (on) and 0 (off), so `== 1` with **Fill** turns a fault indicator red while the fault is on.

## Status cards

The **Status** style turns a **Reading** or **Indicator** into a dashboard card like a machine tile on a floor overview:

- Top: the label and a status dot. The dot follows the on/off state of an indicator, or the colour of the matching value-map entry.
- State line: **On / Off** text for an indicator (for example `Running` and `Stopped`), or the value-map text for a reading.
- Large value: the reading's value, or the indicator's **Value expression**. A status indicator's expression can show another tag, for example the run time in seconds with **Format** set to **Duration**: `ua_RunTime` shows `2:14`.

Add a colour limit with **Fill** to colour the whole card, for example red while a drive fault is on.

## Bar charts

A **Bar chart** shows up to 12 numeric tags side by side, each with its value above the bar and its caption below. All bars share one scale.

- **+ Add bar** adds a bar. For each bar choose the tag, a colour (empty follows the theme accent) and an optional caption (empty shows the tag's label). The arrows reorder bars and × removes one.
- **Scale maximum**: `0` scales to the largest bar; a positive number fixes the top of the scale, for example 3600 for an hour.
- **Format**, **Decimals** and **Unit** in **Look** apply to the bar values, so **Duration** shows downtime counters as `m:ss` or `h:mm`.

## Value maps and expressions

**Value maps** turn numeric codes into text and colour on **Reading** widgets. Three built-in maps are available:

| Map             | Values                                    |
| --------------- | ----------------------------------------- |
| **Motor state** | 0 Stopped, 1 Running, 2 Fault, 3 Starting |
| **Valve state** | 0 Closed, 50 Throttling, 100 Open         |
| **Alarm level** | 0 Normal, 1 Warning, 2 Critical           |

The reading shows the entry that matches the rounded value exactly, otherwise the highest entry below the value.

**Expressions** compute the text of a **Reading**, a **Label** or the value of a status-card **Indicator** from live values, for example `level > 80 ? "High" : "OK"`.

| Element     | Syntax                                                              |
| ----------- | ------------------------------------------------------------------- |
| Tags        | A tag ID such as `level`, or `{tag-id}` for IDs that contain dashes |
| Literals    | Numbers, `"strings"`, `true`, `false`                               |
| Arithmetic  | `+ - * /`, unary `-`                                                |
| Comparison  | `== != < <= > >=`                                                   |
| Logic       | `&&                                                                 |     | !`  |
| Conditional | `condition ? a : b`                                                 |

Expressions are limited to 200 characters and 32 levels of nesting. An invalid expression shows the widget's normal text instead.

## Buttons, page links and dialogs

A **Button** has one of five actions:

| Action          | Behaviour                                                           | Needs               |
| --------------- | ------------------------------------------------------------------- | ------------------- |
| **Momentary**   | Writes on while pressed, off on release                             | Writable on/off tag |
| **Toggle**      | Flips the tag                                                       | Writable on/off tag |
| **Write value** | Writes a fixed value; on/off tags receive on for any non-zero value | Any writable tag    |
| **Go to page**  | Switches to a page                                                  | A target page       |
| **Open dialog** | Opens a page as a pop-up dialog                                     | A target page       |

A **Page link** opens its target **as Page** or as a **Pop-up dialog**. Pages that something opens as a dialog are listed under **Dialogs** in the screen tree.

## Input controls

**Dropdown**, **Segmented control**, **Stepper**, **Number input** and **Preset picker** start as compact rows; **Style** in **Look** switches them to **Card** or **Bare**. Like the other controls they carry the **PLC** mark on PLC tags, show a padlock for accounts that may not write, and are disabled while the value has no signal or a write is in progress. Every value goes through the normal [write checks](operating.md#plc-writes-and-locks).

- **Options** (dropdown and segmented control): each option has a **value** and a **label**. Select **+ Add option** to add one (up to 16) and × to remove one. Values must be different. On an on/off tag, use the values `0` (off) and `1` (on), at most two options. A dropdown whose tag holds a value without an option shows that value until an option is chosen.
- **Step** (stepper): the amount **−** and **+** change the value, for example `0.5`. A step past the minimum or maximum stops at the limit.
- **Number input** works on numeric tags. Text tags are not supported.
- **Preset picker**: lists every preset of the project in order and loads the chosen one; see [Presets](operating.md#presets). Tick **Ask before loading** to have operators confirm first. The picker has no tag binding.

Changing a widget's **Type** between these kinds and other controls keeps its tag and gives it default options or a step of `1`.

## Layers

Each page, component and template has up to 8 layers. In the **Layers** section of the screen tree you can:

- **Add layer**, rename it, and move it up or down.
- Hide a layer in the designer with the eye icon, or lock it against edits.
- Set its visibility at runtime: **Always shown**, or **Only while** a chosen on/off tag is on.
- Remove a layer. Its widgets move to another layer.

## Template

The template is a shared frame, such as a title bar, clock and page links, shown on every page that has **Show the shared template on this page** ticked.

- Create it with **Create template from header preset** in the **Page** inspector. The preset adds a title, page links, a footer separator and a clock.
- Open it with **Edit template** or from the screen tree. While you edit, a banner reads **Editing the template · changes update every page that shows it**.
- Widgets in the template follow anchoring rules so they stay at the edges when a page is larger than the template.
- Set **Template size**, or **Remove template**. A page smaller than the template is reported as an issue.

## Components and faceplates

A component is a reusable group of widgets with parameters, for example a pump faceplate with a run toggle, a speed setpoint and a status light. Every instance updates when you change the component.

**Create a component:**

1. Select the widgets and choose **Make component** from the context menu.
2. In the component inspector, set **Component name** and the parameters. Each parameter has a name, an ID written as `$id` in bindings, a type (**Number** or **On/off**), and **Needs a writable tag** for parameters that drive controls. Select **Add parameter** for more. A component holds up to 16 parameters.
3. Set the component **Size** if needed.

While you edit a component, a banner reads **Editing component … · changes update all N instances**. Select **Back to** to return to the page.

**Place and bind an instance:**

1. Add the component from the **Components** group of **Add widget…**.
2. Bind each parameter to a tag. **Bind by prefix** fills every parameter at once with prefix plus parameter ID, which suits PLCs with consistent naming.
3. Double-click an instance to edit its component.

## Validation, saving and undo

- **Issues.** The status bar below the canvas shows **No issues** or the number of issues. When there are any, a red **N issues** button appears beside **Save**. Select it to list problems that would stop the layout from saving, such as missing bindings, wrong tag types or pages smaller than the template. Select an issue to jump to the widget.
- **Save status.** **Saved**, **Unsaved** or **Saving…**.
- **Save** publishes the layout to every panel (Ctrl+S). It is disabled while offline, without changes, or after a conflict.
- **Conflict.** If another panel published a different layout, you see **Another panel published a different layout. Discard changes to load it. Your draft cannot overwrite it.**
- **Discard changes** reloads the published layout after a confirmation.
- **Undo** (Ctrl+Z) and **Redo** (Ctrl+Y or Ctrl+Shift+Z) step back and forward through your edits.

Your draft survives switching to other pages of the panel. The browser warns you before you close a tab with unsaved changes.

## Preview and operator view

- **Preview** renders the page with live values as operators see it, without the editing frame. Controls and navigation do not operate in the designer. On a reflow page, the **Tablet** and **Phone** buttons preview the stacked layout; see [Responsive pages](#responsive-pages).
- **Operator view** opens the full-screen operator view in a new tab. It shows the published layout, so save first.

## Translations

The language picker in the top bar switches the app's own text. To switch your screen text as well, translate it per project. Select **Translations** next to **Edit** and **Preview** in the designer toolbar.

- **Translatable text.** The view lists every text an operator reads on the project's pages, template and components: page names, widget labels (including button, page-link and label widgets), on and off texts, bar chart labels, and the texts of value maps that a widget uses. Each text is listed once. A label used on ten screens is translated once.
- **Languages.** Pick a language from **Add language…**. The list holds the same languages as the top bar (`EN`, `FR`). Select **×** on a language chip to remove that language and its translations.
- **Translate.** Each enabled language has its own column. Type the translation beside the source text. Select **Missing only** to list just the texts that lack a translation in some language.
- **Fallback.** A text without a translation shows as written. Operators who pick a language the project does not translate see the source text throughout.
- **Export CSV** downloads `screen-translations.csv` in UTF-8. The first row is `source,<language codes>`, for example `source,en,fr`, and each further row holds one source text and its translations. Send this file to a translator.
- **Import CSV** reads such a file. Each row replaces the translations of its source text, and an empty cell clears that translation. A language column the project lacks is added. Rows that are malformed, listed twice, or not on any screen are skipped and reported. A header that is not `source` followed by known language codes rejects the whole file.

Translations are part of the draft. Save publishes them with the layout, and undo steps back through them. The canvas and **Preview** show the draft's translations in the language the top bar has selected. Operator screens, the full-screen view and pop-up dialogs show the published translations. Translations of a text are dropped when it no longer appears on any screen and you next edit the translations.

## Keyboard shortcuts

| Shortcut             | Action                               |
| -------------------- | ------------------------------------ |
| Ctrl+S               | Save and publish                     |
| Ctrl+Z               | Undo                                 |
| Ctrl+Y, Ctrl+Shift+Z | Redo                                 |
| Ctrl+= or Ctrl++     | Zoom in                              |
| Ctrl+-               | Zoom out                             |
| Ctrl+0               | Fit to window                        |
| Ctrl+D               | Duplicate selection                  |
| Ctrl+A               | Select all                           |
| Ctrl+C, Ctrl+V       | Copy, paste                          |
| Delete, Backspace    | Remove selection                     |
| Arrow keys           | Nudge 10 px (Shift: 1 px)            |
| Esc                  | Clear selection, cancel pipe drawing |
| Alt (while dragging) | Free placement without guides        |
| `/`                  | Search widgets in the screen tree    |

## Limits

| Item                                      | Limit                                                 |
| ----------------------------------------- | ----------------------------------------------------- |
| Pages                                     | 32                                                    |
| Widgets per page, component or template   | 120                                                   |
| Layers per page                           | 8                                                     |
| Components                                | 32, each with up to 16 parameters                     |
| Page name                                 | 32 characters                                         |
| Widget label                              | 48 characters                                         |
| Screen size                               | 320–3840 × 240–8000 px                                |
| Expression                                | 200 characters                                        |
| Bars per bar chart                        | 12                                                    |
| Options per dropdown or segmented control | 16                                                    |
| Uploaded image                            | 150 KB                                                |
| Translated texts                          | 2,000, each text and translation up to 500 characters |

See [Project schema](../reference/project-schema.md) for every schema limit.

## Related

- [Custom graphics](custom-graphics.md)
- [PLC and automation](plc-and-automation.md)
- [Operating the HMI](operating.md)
- [Project schema reference](../reference/project-schema.md)
