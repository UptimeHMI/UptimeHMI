import { SlidersHorizontal } from "lucide-react";
import { defineWidget, type FaceProps } from "@uptimehmi/widget-sdk";
import {
  limitFields,
  toneOf,
  watchesHigh,
  watchesLow,
  zoneNames,
  zoneOf,
  type Limits,
  type Zone,
} from "../_shared/limits.ts";
import { meter } from "../_shared/meter.ts";
import { decimalsField, numberOf, shareOf, show, withUnit } from "../_shared/numbers.ts";
import { StateTag } from "./StateTag.tsx";

type Part = { zone: Zone; from: number; to: number; caption: string };

/** The range of the tag, cut where the limits are. Parts are shares of the whole bar. */
function partsOf(limits: Limits, tag: NonNullable<FaceProps["tag"]>): Part[] {
  const start = watchesLow(limits) ? shareOf(limits.low, tag) : 0;
  const end = Math.max(start, watchesHigh(limits) ? shareOf(limits.high, tag) : 1);
  const parts: Part[] = [
    { zone: "low", from: 0, to: start, caption: `below ${withUnit(String(limits.low), tag)}` },
    { zone: "normal", from: start, to: end, caption: "" },
    { zone: "high", from: end, to: 1, caption: `above ${withUnit(String(limits.high), tag)}` },
  ];
  return parts.filter((part) => part.to > part.from);
}

const percent = (share: number) => `${share * 100}%`;

export const zoneBar = defineWidget({
  id: "calm-zones",
  title: "Zone bar",
  description: "The range of a value as low, normal and high zones, with a marker",
  category: "Calm",
  icon: SlidersHorizontal,
  size: [820, 200],
  bind: "number",
  slots: { target: { title: "Target", bind: "number" } },
  fields: { decimals: decimalsField, ...limitFields },
  Face: ({ label, tag, value, slots, props }) => {
    const reading = numberOf(value);
    const target = numberOf(slots.target.value);
    const zone = reading === undefined ? undefined : zoneOf(props, reading);
    return (
      <div className="calm" data-tone={toneOf(props, reading)}>
        <div className="calm-row">
          <span className="calm-label">{label}</span>
          {target !== undefined && (
            <span className="calm-note">
              <span className="calm-target" />
              Target {withUnit(show(target, props.decimals), slots.target.tag)}
            </span>
          )}
          <StateTag limits={props} value={reading} />
        </div>
        {tag && (
          <div className="calm-track" {...meter(label, tag, reading, props.decimals)}>
            {partsOf(props, tag).map((part) => (
              <div
                key={part.zone}
                className="calm-zone"
                data-active={part.zone === zone}
                style={{ left: percent(part.from), width: percent(part.to - part.from) }}
              >
                <i />
                <span>
                  {zoneNames[part.zone]} {part.caption}
                </span>
              </div>
            ))}
            {target !== undefined && (
              <span className="calm-target" style={{ left: percent(shareOf(target, tag)) }} />
            )}
            {reading !== undefined && (
              <span className="calm-marker" style={{ left: percent(shareOf(reading, tag)) }}>
                <b>{withUnit(show(reading, props.decimals), tag)}</b>
              </span>
            )}
          </div>
        )}
      </div>
    );
  },
});
