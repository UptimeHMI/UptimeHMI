import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { readProps, readSlots, type AnyWidget } from "@uptimehmi/widget-sdk";
import type { Bind } from "@uptimehmi/model/binds.ts";
import type { Tag, Values } from "@uptimehmi/model/tags.ts";
import pack from "../../../widget-packs/board/index.tsx";

afterEach(cleanup);

const number = { type: "number", unit: "°C", min: 10, max: 90, writable: false } as const;
const flag = { type: "boolean", unit: "", min: 0, max: 1, writable: false } as const;
const catalog = [
  { ...number, id: "temp", label: "Tank" },
  { ...number, id: "goal", label: "Goal", min: 35, max: 65, writable: true },
  { ...flag, id: "runs", label: "Pump running" },
  { ...flag, id: "pump", label: "Pump enable", writable: true },
] as Tag[];

function draw(
  id: string,
  values: Values,
  props = {},
  slots: Record<string, string> = {},
  write?: (tag: string, value: unknown) => Promise<void>,
) {
  const widget = pack.find((item) => item.id === id) as unknown as AnyWidget;
  const binds = Object.fromEntries(
    Object.entries(slots).map(([slot, tag]): [string, Bind] => [slot, { from: "tag", tag }]),
  );
  return render(
    <widget.Face
      label="Hot water"
      tag={catalog[0]}
      value={values.temp}
      values={values}
      props={readProps(widget.fields, props)}
      slots={readSlots(widget.slots ?? {}, binds, catalog, values, write)}
      write={write}
    />,
  );
}
const limits = { watch: "both", low: 40, high: 65 };

test("the main reading says how far it is from the setpoint, and marks it", () => {
  const { container } = draw("board-main", { temp: 49.7, goal: 50 }, limits, { target: "goal" });
  expect(screen.getByText("0.3 °C below target")).toBeTruthy();
  expect(container.querySelector<HTMLElement>(".board-track b")?.style.left).toBe("50%");
  expect(screen.getByRole("meter").getAttribute("aria-valuetext")).toBe("49.7 °C");
});

test("a value outside its limits is named and coloured", () => {
  const { container } = draw("board-main", { temp: 39.9 }, limits);
  expect(screen.getByText("Low")).toBeTruthy();
  expect(container.querySelector("[data-tone=warning]")).toBeTruthy();
  cleanup();
  const vessel = draw("board-vessel", { temp: 70 }, { ...limits, severity: "alarm" });
  expect(screen.getByText("High")).toBeTruthy();
  expect(vessel.container.querySelector("[data-tone=alarm]")).toBeTruthy();
  expect(vessel.container.querySelectorAll(".board-vessel > b")).toHaveLength(2);
});

test("the buttons move the setpoint and stop at the ends of its range", () => {
  const write = vi.fn(() => Promise.resolve());
  draw("board-main", { temp: 50, goal: 64 }, { step: 5 }, { target: "goal" }, write);
  fireEvent.click(screen.getByRole("button", { name: "Goal: up by 5" }));
  fireEvent.click(screen.getByRole("button", { name: "Goal: down by 5" }));
  expect(write.mock.calls).toEqual([
    ["goal", 65],
    ["goal", 59],
  ]);
  cleanup();
  draw("board-main", { temp: 50, goal: 65 }, {}, { target: "goal" }, write);
  expect(screen.getByRole<HTMLButtonElement>("button", { name: /up by/ }).disabled).toBe(true);
});

test("a row is a switch only when its tag can be written", () => {
  const write = vi.fn(() => Promise.resolve());
  const slots = { a: "pump", b: "runs", c: "temp" };
  const values = { temp: 50, pump: true, runs: false };
  draw("board-rows", values, { aName: "Pump" }, slots, write);
  const control = screen.getByRole("switch", { name: /Pump/ });
  expect(control.getAttribute("aria-checked")).toBe("true");
  fireEvent.click(control);
  expect(write).toHaveBeenCalledWith("pump", false);
  expect(screen.getAllByRole("switch")).toHaveLength(1);
  expect(screen.getByText("Off")).toBeTruthy();
});

test("without the right to write, switches and buttons are disabled", () => {
  draw("board-rows", { pump: true }, {}, { a: "pump" });
  expect(screen.getByRole<HTMLButtonElement>("switch").disabled).toBe(true);
  cleanup();
  draw("board-equipment", { temp: 50, goal: 50 }, {}, { adjust: "goal" });
  for (const button of screen.getAllByRole<HTMLButtonElement>("button"))
    expect(button.disabled).toBe(true);
});

test("equipment says whether it runs, and never guesses", () => {
  draw("board-equipment", { temp: 50, runs: false }, {}, { running: "runs" });
  expect(screen.getByText("Stopped")).toBeTruthy();
  cleanup();
  draw("board-equipment", { temp: 50 }, {}, { running: "runs" });
  expect(screen.getByText("No reading")).toBeTruthy();
});

test.each(["board-main", "board-vessel", "board-equipment"])(
  "%s shows no number and no alarm without a trustworthy reading",
  (id) => {
    const { container } = draw(id, {}, limits);
    expect(screen.getByText("No reading")).toBeTruthy();
    expect(screen.getByText("—")).toBeTruthy();
    expect(container.querySelector("[data-tone], [data-on=true], .board-vessel > i")).toBeNull();
  },
);
