import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { readProps, readSlots, type AnyWidget } from "@uptimehmi/widget-sdk";
import type { Bind } from "@uptimehmi/model/binds.ts";
import type { Tag, Values } from "@uptimehmi/model/tags.ts";
import pack from "../../../widget-packs/calm/index.tsx";

afterEach(cleanup);

const number = { type: "number", unit: "°C", min: 10, max: 90, writable: false } as const;
const catalog = [
  { ...number, id: "temp", label: "Tank" },
  { ...number, id: "goal", label: "Goal" },
  { id: "pump", label: "Pump", type: "boolean", unit: "", min: 0, max: 1, writable: false },
] as Tag[];

function draw(id: string, values: Values, props = {}, binds: Record<string, Bind> = {}) {
  const widget = pack.find((item) => item.id === id) as unknown as AnyWidget;
  return render(
    <widget.Face
      label="Hot water"
      tag={catalog[0]}
      value={values.temp}
      values={values}
      props={readProps(widget.fields, props)}
      slots={readSlots(widget.slots ?? {}, binds, catalog, values)}
    />,
  );
}
const limits = { watch: "both", low: 40, high: 65 };
const target: Record<string, Bind> = { target: { from: "tag", tag: "goal" } };

test("the big figure says how far the value is from its target", () => {
  draw("calm-figure", { temp: 49.7, goal: 52 }, limits, target);
  expect(screen.getByText("2.3 °C below target")).toBeTruthy();
  expect(screen.getByText("Normal")).toBeTruthy();
});

test("a value outside its limits is named and coloured, and one on a limit is normal", () => {
  const low = draw("calm-meter", { temp: 39.9 }, limits);
  expect(screen.getByText("Low")).toBeTruthy();
  expect(low.container.querySelector("[data-tone=warning]")).toBeTruthy();
  cleanup();
  const edge = draw("calm-meter", { temp: 40 }, limits);
  expect(screen.getByText("Normal")).toBeTruthy();
  expect(edge.container.querySelector("[data-tone]")).toBeNull();
  cleanup();
  draw("calm-meter", { temp: 70 }, { ...limits, severity: "alarm" });
  expect(screen.getByText("High")).toBeTruthy();
});

test("the zone bar cuts the range at the limits and marks the value", () => {
  const { container } = draw("calm-zones", { temp: 50, goal: 52 }, limits, target);
  const zones = [...container.querySelectorAll<HTMLElement>(".calm-zone")];
  expect(zones.map((zone) => zone.style.width)).toEqual(["37.5%", "31.25%", "31.25%"]);
  expect(zones.map((zone) => zone.dataset.active)).toEqual(["false", "true", "false"]);
  expect(container.querySelector<HTMLElement>(".calm-marker")?.style.left).toBe("50%");
  expect(screen.getByRole("meter").getAttribute("aria-valuetext")).toBe("50.0 °C");
});

test("the meter card shows a second tag as running or stopped", () => {
  draw("calm-meter", { temp: 50, pump: false }, {}, { running: { from: "tag", tag: "pump" } });
  expect(screen.getByText("Stopped")).toBeTruthy();
});

test.each(["calm-figure", "calm-zones", "calm-meter"])(
  "%s shows no number and no marker without a trustworthy reading",
  (id) => {
    const { container } = draw(id, {}, limits, target);
    expect(screen.getByText("No reading")).toBeTruthy();
    expect(container.querySelector(".calm-marker, [data-active=true], [data-tone]")).toBeNull();
    expect(container.querySelector(".calm-ticks [data-on=true]")).toBeNull();
  },
);
