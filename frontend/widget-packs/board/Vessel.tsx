import { Container } from "lucide-react";
import { defineWidget } from "@uptimehmi/widget-sdk";
import {
  limitFields,
  toneOf,
  watchesHigh,
  watchesLow,
  zoneNames,
  zoneOf,
} from "../_shared/limits.ts";
import { meter } from "../_shared/meter.ts";
import { decimalsField, numberOf, shareOf, show } from "../_shared/numbers.ts";
import { Card } from "./Card.tsx";
import { Figure } from "./Figure.tsx";

export const vessel = defineWidget({
  id: "board-vessel",
  title: "Vessel",
  description: "A level that fills its card, with lines at the limits",
  category: "Board",
  icon: Container,
  size: [190, 305],
  bind: "number",
  slots: { filling: { title: "Filling", bind: "boolean" } },
  fields: { decimals: { ...decimalsField, fallback: 0 }, ...limitFields },
  Face: ({ label, tag, value, slots, props }) => {
    const reading = numberOf(value);
    const tone = toneOf(props, reading);
    const lines = [
      ...(watchesLow(props) ? [props.low] : []),
      ...(watchesHigh(props) ? [props.high] : []),
    ];
    const calm = slots.filling.value ? "Filling" : zoneNames.normal;
    return (
      <Card
        title={label}
        tone={tone}
        on={reading === undefined ? undefined : true}
        state={
          reading === undefined ? "No reading" : tone ? zoneNames[zoneOf(props, reading)] : calm
        }
      >
        <div className="board-vessel" {...meter(label, tag, reading, props.decimals)}>
          {reading !== undefined && <i style={{ height: `${shareOf(reading, tag) * 100}%` }} />}
          {lines.map((limit) => (
            <b key={limit} style={{ bottom: `${shareOf(limit, tag) * 100}%` }}>
              {limit}
            </b>
          ))}
          <Figure size="large" text={show(reading, props.decimals)} unit={tag?.unit} />
        </div>
      </Card>
    );
  },
});
