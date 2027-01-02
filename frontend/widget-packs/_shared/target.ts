import { show } from "./numbers.ts";

/** How far a value is from its target, in words. */
export function distance(value: number, target: number, decimals: number, unit = ""): string {
  const gap = value - target;
  const text = show(Math.abs(gap), decimals);
  if (Number(text) === 0) return "At target";
  return `${text}${unit ? ` ${unit}` : ""} ${gap > 0 ? "above" : "below"} target`;
}
