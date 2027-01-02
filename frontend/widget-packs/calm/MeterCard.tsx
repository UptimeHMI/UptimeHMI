import { AudioLines } from "lucide-react";
import { defineWidget, field } from "@uptimehmi/widget-sdk";
import { limitFields, toneOf } from "../_shared/limits.ts";
import { decimalsField, numberOf, shareOf, show, withUnit } from "../_shared/numbers.ts";
import { Figure } from "./Figure.tsx";
import { StateTag } from "./StateTag.tsx";

const ticks = Array.from({ length: 36 }, (_, i) => i);

export const meterCard = defineWidget({
  id: "calm-meter",
  title: "Meter card",
  description: "A large number over a row of ticks that fills with the value",
  category: "Calm",
  icon: AudioLines,
  size: [295, 200],
  bind: "number",
  slots: { running: { title: "Running", bind: "boolean" } },
  fields: {
    decimals: decimalsField,
    look: field.choice({ title: "Look", choices: ["light", "dark"], fallback: "light" }),
    ...limitFields,
  },
  Face: ({ label, tag, value, slots, props }) => {
    const reading = numberOf(value);
    const filled = reading === undefined ? 0 : shareOf(reading, tag) * ticks.length;
    const running = slots.running.value;
    return (
      <div className="calm calm-meter" data-look={props.look} data-tone={toneOf(props, reading)}>
        <div className="calm-row">
          <span className="calm-label">{label}</span>
          <StateTag limits={props} value={reading} />
          {running !== undefined && (
            <span className="calm-state" data-on={running}>
              {running ? "Running" : "Stopped"}
            </span>
          )}
        </div>
        <Figure text={show(reading, props.decimals)} unit={tag?.unit} />
        <div className="calm-ticks" aria-hidden="true">
          {ticks.map((i) => (
            <i key={i} data-on={i < filled} />
          ))}
        </div>
        {tag && (
          <div className="calm-row calm-ends">
            <span>{tag.min}</span>
            <span>{withUnit(String(tag.max), tag)}</span>
          </div>
        )}
      </div>
    );
  },
});
