import { Gauge } from "lucide-react";
import { defineWidget, field } from "@uptimehmi/widget-sdk";
import { limitFields, toneOf, zoneNames, zoneOf } from "../_shared/limits.ts";
import { decimalsField, numberOf, shareOf, show } from "../_shared/numbers.ts";
import { distance } from "../_shared/target.ts";
import { Adjust } from "./Adjust.tsx";
import { Card } from "./Card.tsx";
import { Figure } from "./Figure.tsx";
import { Scale } from "./Scale.tsx";

export const mainReading = defineWidget({
  id: "board-main",
  title: "Main reading",
  description: "The number that matters most, with its setpoint and how far away it is",
  category: "Board",
  icon: Gauge,
  size: [400, 305],
  bind: "number",
  slots: { target: { title: "Setpoint", bind: "writable" } },
  fields: {
    decimals: decimalsField,
    step: field.number({ title: "Button step", fallback: 1, min: 0.1 }),
    ...limitFields,
  },
  Face: ({ label, tag, value, slots, props }) => {
    const reading = numberOf(value);
    const target = numberOf(slots.target.value);
    const tone = toneOf(props, reading);
    const gap =
      reading !== undefined && target !== undefined
        ? distance(reading, target, props.decimals, tag?.unit)
        : undefined;
    return (
      <Card
        title={label}
        tone={tone}
        state={
          reading === undefined ? "No reading" : tone ? zoneNames[zoneOf(props, reading)] : gap
        }
      >
        <Figure size="main" text={show(reading, props.decimals)} unit={tag?.unit} />
        <Scale label={label} tag={tag} value={value} decimals={props.decimals}>
          {(share) => (
            <div className="board-track">
              <i style={{ width: `${share * 100}%` }} />
              {target !== undefined && <b style={{ left: `${shareOf(target, tag) * 100}%` }} />}
            </div>
          )}
        </Scale>
        <Adjust slot={slots.target} by={props.step} />
      </Card>
    );
  },
});
