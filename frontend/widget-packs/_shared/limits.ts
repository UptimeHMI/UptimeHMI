import { field } from "@uptimehmi/widget-sdk";

export type Zone = "low" | "normal" | "high";

const sides = ["none", "low", "high", "both"] as const;

/** The settings of every widget with limits: where the normal range starts and ends, and how loud leaving it is. */
export const limitFields = {
  watch: field.choice({ title: "Limits", choices: sides, fallback: "none" }),
  low: field.number({ title: "Low below", fallback: 0 }),
  high: field.number({ title: "High above", fallback: 100 }),
  severity: field.choice({
    title: "Outside the limits",
    choices: ["warning", "alarm"],
    fallback: "warning",
  }),
};

export type Limits = {
  watch: (typeof sides)[number];
  low: number;
  high: number;
  severity: "warning" | "alarm";
};

export const watchesLow = ({ watch }: Limits) => watch === "low" || watch === "both";
export const watchesHigh = ({ watch }: Limits) => watch === "high" || watch === "both";

export function zoneOf(limits: Limits, value: number): Zone {
  if (watchesLow(limits) && value < limits.low) return "low";
  if (watchesHigh(limits) && value > limits.high) return "high";
  return "normal";
}

/** The name of the colour a card takes: none while the value is normal or unknown. */
export const toneOf = (limits: Limits, value: number | undefined) =>
  value === undefined || zoneOf(limits, value) === "normal" ? undefined : limits.severity;

export const zoneNames: Record<Zone, string> = { low: "Low", normal: "Normal", high: "High" };
