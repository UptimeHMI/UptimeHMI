import type { SlotReading } from "@uptimehmi/widget-sdk";
import { numberOf, show, withUnit } from "../_shared/numbers.ts";

type Props = { slot: SlotReading<"writable">; by: number };

/** Moves a setpoint up and down in steps, inside the range of its tag. */
export function Adjust({ slot: { tag, value, write }, by }: Props) {
  const now = numberOf(value);
  if (!tag) return null;
  const button = (step: number, sign: string, word: string) => {
    const next = now === undefined ? undefined : Math.min(tag.max, Math.max(tag.min, now + step));
    return (
      <button
        type="button"
        className="board-step"
        aria-label={`${tag.label}: ${word} by ${by}`}
        disabled={!write || next === undefined || next === now}
        onClick={() => next !== undefined && void write?.(next)}
      >
        {sign}
      </button>
    );
  };
  return (
    <div className="board-foot">
      <span>{tag.label}</span>
      {button(-by, "−", "down")}
      <b className="board-set">{withUnit(show(now, Number.isInteger(now) ? 0 : 1), tag)}</b>
      {button(by, "+", "up")}
    </div>
  );
}
