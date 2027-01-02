import type { ReactNode } from "react";
import type { FaceProps } from "@uptimehmi/widget-sdk";
import { meter } from "../_shared/meter.ts";
import { numberOf, shareOf, withUnit } from "../_shared/numbers.ts";

type Props = {
  label: string;
  tag: FaceProps["tag"];
  value: unknown;
  decimals: number;
  children: (share: number) => ReactNode;
};

/** A drawing of where a value sits in its range, with the ends of the range under it. */
export function Scale({ label, tag, value, decimals, children }: Props) {
  const reading = numberOf(value);
  return (
    <div>
      <div {...meter(label, tag, reading, decimals)}>
        {children(reading === undefined ? 0 : shareOf(reading, tag))}
      </div>
      {tag && (
        <div className="board-ends">
          <span>{tag.min}</span>
          <span>{withUnit(String(tag.max), tag)}</span>
        </div>
      )}
    </div>
  );
}
