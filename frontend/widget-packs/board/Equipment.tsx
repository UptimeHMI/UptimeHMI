import { Fan } from "lucide-react";
import { defineWidget, field } from "@uptimehmi/widget-sdk";
import { limitFields, toneOf, zoneNames, zoneOf } from "../_shared/limits.ts";
import { decimalsField, numberOf, show, withUnit } from "../_shared/numbers.ts";
import { Adjust } from "./Adjust.tsx";
import { Card } from "./Card.tsx";
import { Figure } from "./Figure.tsx";
import { Scale } from "./Scale.tsx";

const blocks = Array.from({ length: 12 }, (_, i) => i);

/** How much of one block is filled, in percent. */
const fillOf = (share: number, block: number) =>
  Math.min(1, Math.max(0, share * blocks.length - block)) * 100;

export const equipment = defineWidget({
  id: "board-equipment",
  title: "Equipment",
  description: "A machine: whether it runs, its reading, and a second reading or a setpoint",
  category: "Board",
  icon: Fan,
  size: [295, 305],
  bind: "number",
  slots: {
    running: { title: "Running", bind: "boolean" },
    second: { title: "Second reading", bind: "number" },
    adjust: { title: "Setpoint", bind: "writable" },
  },
  fields: {
    decimals: decimalsField,
    step: field.number({ title: "Button step", fallback: 5, min: 0.1 }),
    ...limitFields,
  },
  Face: ({ label, tag, value, slots, props }) => {
    const reading = numberOf(value);
    const tone = toneOf(props, reading);
    const { running, second, adjust } = slots;
    const unknown = reading === undefined || (running.tag && running.value === undefined);
    const state = unknown
      ? "No reading"
      : tone
        ? zoneNames[zoneOf(props, reading)]
        : running.tag && (running.value ? "Running" : "Stopped");
    return (
      <Card title={label} tone={tone} state={state} on={unknown ? undefined : running.value}>
        <Figure size="large" text={show(reading, props.decimals)} unit={tag?.unit} />
        <Scale label={label} tag={tag} value={value} decimals={props.decimals}>
          {(share) => (
            <div className="board-blocks">
              {blocks.map((i) => (
                <i key={i}>
                  <b style={{ width: `${fillOf(share, i)}%` }} />
                </i>
              ))}
            </div>
          )}
        </Scale>
        {second.tag && (
          <div className="board-foot">
            <span>{second.tag.label}</span>
            <b>{withUnit(show(numberOf(second.value), 1), second.tag)}</b>
          </div>
        )}
        <Adjust slot={adjust} by={props.step} />
      </Card>
    );
  },
});
