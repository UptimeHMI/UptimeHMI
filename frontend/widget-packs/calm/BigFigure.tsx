import { CaseUpper } from "lucide-react";
import { defineWidget } from "@uptimehmi/widget-sdk";
import { limitFields, toneOf } from "../_shared/limits.ts";
import { decimalsField, numberOf, show, withUnit } from "../_shared/numbers.ts";
import { distance } from "../_shared/target.ts";
import { Figure } from "./Figure.tsx";
import { StateTag } from "./StateTag.tsx";

export const bigFigure = defineWidget({
  id: "calm-figure",
  title: "Big figure",
  description: "One very large number, with its distance from a target",
  category: "Calm",
  icon: CaseUpper,
  size: [380, 200],
  bind: "number",
  slots: { target: { title: "Target", bind: "number" } },
  fields: { decimals: decimalsField, ...limitFields },
  Face: ({ label, tag, value, slots, props }) => {
    const reading = numberOf(value);
    const target = numberOf(slots.target.value);
    return (
      <div className="calm calm-big" data-tone={toneOf(props, reading)}>
        <span className="calm-label">{label}</span>
        <Figure text={show(reading, props.decimals)} unit={tag?.unit} />
        <div className="calm-row">
          <StateTag limits={props} value={reading} />
          {target !== undefined && (
            <span className="calm-note">
              {reading !== undefined && (
                <b>{distance(reading, target, props.decimals, tag?.unit)}</b>
              )}
              <span>Target {withUnit(show(target, props.decimals), slots.target.tag)}</span>
            </span>
          )}
        </div>
      </div>
    );
  },
});
