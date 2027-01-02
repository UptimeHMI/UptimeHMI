import type { FaceProps } from "@uptimehmi/widget-sdk";
import { show, withUnit } from "./numbers.ts";

/** What a screen reader needs to read a drawn value: its name, its range and the value in words. */
export const meter = (
  label: string,
  tag: FaceProps["tag"],
  reading: number | undefined,
  decimals: number,
) => ({
  role: "meter",
  "aria-label": label,
  "aria-valuemin": tag?.min,
  "aria-valuemax": tag?.max,
  "aria-valuenow": reading,
  "aria-valuetext": reading === undefined ? "No reading" : withUnit(show(reading, decimals), tag),
});
