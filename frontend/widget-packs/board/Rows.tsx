import { Rows3 } from "lucide-react";
import { defineWidget, field, type SlotReading } from "@uptimehmi/widget-sdk";
import { decimalsField, numberOf, show } from "../_shared/numbers.ts";
import { Card } from "./Card.tsx";
import { Figure } from "./Figure.tsx";

type Props = { slot: SlotReading<"any">; name: string; decimals: number };

/** One signal: a switch when it is on/off and writable, a state or a number when it is not. */
function Row({ slot: { tag, value, write }, name, decimals }: Props) {
  if (!tag) return null;
  const title = <b>{name || tag.label}</b>;
  if (tag.type !== "boolean")
    return (
      <div>
        {title}
        <Figure size="row" text={show(numberOf(value), decimals)} unit={tag.unit} />
      </div>
    );
  const state = <span>{value === undefined ? "No reading" : value ? "On" : "Off"}</span>;
  if (!tag.writable)
    return (
      <div>
        {title}
        {state}
      </div>
    );
  return (
    <button
      type="button"
      role="switch"
      className="board-switch"
      aria-checked={value === true}
      disabled={!write || value === undefined}
      onClick={() => void write?.(!value)}
    >
      {title}
      {state}
      <i aria-hidden="true" />
    </button>
  );
}

const nameField = (title: string) => field.text({ title, fallback: "" });

export const rows = defineWidget({
  id: "board-rows",
  title: "Rows",
  description: "Up to four switches, states or readings under each other or side by side",
  category: "Board",
  icon: Rows3,
  size: [295, 245],
  bind: "none",
  slots: {
    a: { title: "First", bind: "any" },
    b: { title: "Second", bind: "any" },
    c: { title: "Third", bind: "any" },
    d: { title: "Fourth", bind: "any" },
  },
  fields: {
    aName: nameField("First name"),
    bName: nameField("Second name"),
    cName: nameField("Third name"),
    dName: nameField("Fourth name"),
    decimals: decimalsField,
    across: field.flag({ title: "Side by side", fallback: false }),
  },
  Face: ({ label, slots, props }) => (
    <Card title={label}>
      <div className="board-rows" data-across={props.across}>
        <Row slot={slots.a} name={props.aName} decimals={props.decimals} />
        <Row slot={slots.b} name={props.bName} decimals={props.decimals} />
        <Row slot={slots.c} name={props.cName} decimals={props.decimals} />
        <Row slot={slots.d} name={props.dName} decimals={props.decimals} />
      </div>
    </Card>
  ),
});
