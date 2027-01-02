import type { FaceProps } from "@uptimehmi/widget-sdk";
import { field } from "@uptimehmi/widget-sdk";

type Tag = NonNullable<FaceProps["tag"]>;

export const decimalsField = field.number({ title: "Decimals", fallback: 1, min: 0, max: 4 });

/** A number that can be drawn, or undefined when there is no trustworthy reading. */
export const numberOf = (value: unknown): number | undefined =>
  typeof value === "number" && Number.isFinite(value) ? value : undefined;

export const show = (value: number | undefined, decimals: number): string =>
  value === undefined ? "—" : value.toFixed(Math.round(decimals));

export const withUnit = (text: string, tag?: Tag): string =>
  tag?.unit ? `${text} ${tag.unit}` : text;

/** Where a value sits in the range of its tag, from 0 to 1. */
export function shareOf(value: number, tag?: Tag): number {
  if (!tag || tag.max <= tag.min) return 0;
  return Math.min(1, Math.max(0, (value - tag.min) / (tag.max - tag.min)));
}
