import { zoneNames, zoneOf, type Limits } from "../_shared/limits.ts";

type Props = { limits: Limits; value: number | undefined };

/** Says in words whether the value is inside its limits, so the colour is never the only sign. */
export function StateTag({ limits, value }: Props) {
  if (value === undefined) return <span className="calm-state">No reading</span>;
  if (limits.watch === "none") return null;
  const zone = zoneOf(limits, value);
  return (
    <span className="calm-state" data-zone={zone}>
      {zoneNames[zone]}
    </span>
  );
}
