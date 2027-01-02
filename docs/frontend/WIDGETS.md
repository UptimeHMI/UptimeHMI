# Add a widget or a theme

Neither needs a change to the backend, the designer or any list. The app finds them by folder.

## Which kind of widget

| | React widget (this page) | Installed widget |
|---|---|---|
| Lives in | `frontend/widget-packs/<id>/` | The project's `widgets/` folder on the station |
| Added by | A developer, then a build | An engineer, from **Add widget > Install widget folder** |
| Runs | As part of the page, with full access | In a sandboxed frame |
| Good for | Widgets you own and maintain | Site-specific or less trusted widgets |

Installed widgets are covered in [Custom graphics](../guide/custom-graphics.md#project-sdk-widgets).

## Create a React widget

From `frontend/`, with `pnpm dev` running:

```powershell
pnpm new:widget acme-mixer
```

This creates `widget-packs/acme-mixer/index.tsx`. The widget appears in **Add widget** under its `category`, and the page updates as you edit.

```tsx
import { Blend } from "lucide-react";
import { defineWidget, field } from "@uptimehmi/widget-sdk";

export default defineWidget({
  id: "acme-mixer",
  title: "Mixer",
  description: "Agitator speed and motor",
  category: "Acme",
  icon: Blend,
  size: [200, 90],
  bind: "number",
  slots: {
    motor: { title: "Motor", bind: "writable" },
  },
  fields: {
    caption: field.text({ title: "Caption", fallback: "Mixer", bindable: true }),
    limit: field.number({ title: "Limit", fallback: 120, min: 0 }),
  },
  Face: ({ props, tag, value, slots }) => (
    <div>
      {props.caption}
      <strong style={{ color: Number(value) > props.limit ? "var(--red)" : "var(--text)" }}>
        {typeof value === "number" ? value.toFixed(0) : "--"} {tag?.unit}
      </strong>
      <button
        disabled={!slots.motor.write}
        onClick={() => void slots.motor.write?.(!slots.motor.value)}
      >
        {slots.motor.value ? "Stop" : "Start"}
      </button>
    </div>
  ),
});
```

| Key | Meaning |
|---|---|
| `id` | Stored in saved pages, so never change it after a release. Lower case, and not a built-in kind |
| `category` | Heading in **Add widget**: a built-in one such as `Instruments`, or a new name. Default `Custom` |
| `icon` | Shown in **Add widget** and the widget tree. A `lucide-react` icon, or any component that takes `size` |
| `size` | Starting width and height in pixels |
| `bind` | Which tags can be picked: `none`, `number`, `boolean`, `writable`, `any` or `optional` (the default) |
| `fields` | Settings. The inspector builds the form from them |
| `slots` | Extra tags for the engineer to pick. See below |
| `tags` | Fixed tag ids the widget reads from `values`, besides the one it is bound to |

A file may also export a list: `export default [defineWidget(...), defineWidget(...)]`.

### Fields

`field.text`, `field.number` (`min`, `max`), `field.flag` and `field.choice` (`choices`). Each takes `title` and `fallback`. Add `bindable: true` to let the engineer drive the setting from a tag, an expression or a role. A saved value that no longer fits is replaced by the fallback.

### Several tags

`bind` is the widget's main tag. Each entry in `slots` adds a tag picker to the inspector: `{ title, bind }`, where `bind` is `number`, `boolean`, `writable` or `any`. `Face` receives one reading per slot:

| Property | Meaning |
|---|---|
| `slots.motor.tag` | The tag the engineer picked, or `undefined` |
| `slots.motor.value` | Its value, or `undefined` when there is no trustworthy reading |
| `slots.motor.write` | `write(value)`. Missing when the tag is read-only or this person may not write now |

Slots are saved as normal tag bindings, so live updates, components and the "tag in use" checks all work. Slot names use letters and digits only. A widget can have up to 8 slots and bindable fields together, which is the server's limit.

### What `Face` receives

| Prop | Meaning |
|---|---|
| `label` | The widget's label |
| `tag` | The bound tag: `id`, `label`, `unit`, `min`, `max`, `writable` |
| `value` | Its value, or `undefined` when there is no trustworthy reading |
| `values` | The page's live values by tag id |
| `props` | The settings, typed from `fields` |
| `slots` | One reading per slot |
| `write` | `write(tagId, value)`. Missing when this person may not write now |

### Rules

- Always handle `value === undefined`. A zero in place of a missing reading can mislead an operator.
- Use the theme's colours, such as `var(--text)`, `var(--muted)`, `var(--panel)`, `var(--accent)`, `var(--green)` and `var(--red)`.
- Show state with text or shape as well as colour.
- Import only from `@uptimehmi/widget-sdk`, `react`, `lucide-react`, your own files and `widget-packs/_shared`, which holds what the built-in packs share: limits, numbers, the distance to a setpoint, and the labels a screen reader needs. A test stops a widget importing other parts of the app.

A pack that fails to load is skipped and named in the browser console. The server still checks the role, range and lock of every write.

## Create a theme

There are two ways:

- **In the app:** engineers select **Project** > **Themes** > **New theme**. It needs no code or rebuild, and is saved with the project. See [App themes](../guide/screen-designer.md#app-themes).
- **In the source code:** the theme ships with every build. A theme exported from the app is the same kind of file, so you can copy it into `frontend/themes/`.

```powershell
pnpm new:theme night-shift
```

For what colours cannot say, such as the font, the page background or the surface of cards, add a CSS file of the same name (`themes/night-shift.css`) and start each rule with `:root[data-theme="night-shift"]`. `themes/evergreen.css` is an example. A theme made in the app holds colours only.

Edit the colours in `themes/night-shift.json`, then pick **Night shift** from the theme menu. `pnpm test` checks that every colour is present and that text is readable. The four basic themes are in `apps/hmi/src/css/themes.css`.
