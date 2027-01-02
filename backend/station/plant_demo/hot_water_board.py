"""The plant board of the hot-water demo plant, drawn with the widgets of the `board` pack."""

from typing import Any

from station.plant_demo.build import _page, _rows, _style, _trend, _w


def board() -> dict[str, Any]:
    """The whole plant on one page with tall numbers, made for a large or distant screen."""
    return _page(
        "board",
        "Plant board",
        [
            _board(
                "main",
                "temp",
                "Hot water",
                (20, 90, 400, 305),
                "ua_TankTemp",
                {"watch": "both", "low": 40, "high": 65},
                target="ua_TempSetpoint",
            ),
            _board(
                "vessel",
                "level",
                "Tank level",
                (440, 90, 190, 305),
                "ua_TankLevel",
                {"watch": "low", "low": 25},
                filling="ua_MakeupValveOpen",
            ),
            _board(
                "equipment",
                "heat",
                "Heat pump",
                (650, 90, 295, 305),
                "ua_HeatPumpPower",
                running="ua_HeatPumpRunning",
                second="ua_Cop",
            ),
            _w("alarmlist", "board-alarms", "Alarms", "", (965, 90, 295, 305), maxRows=5),
            _trend(
                "board-trend", "Hot water, last 60 minutes", "ua_TankTemp", (20, 415, 610, 195), 60
            )
            | {"style": _style(valueSize="sm")},
            _board(
                "rows",
                "temps",
                "Temperatures",
                (20, 630, 610, 90),
                props={"across": True, "aName": "Supply", "bName": "Return", "cName": "Outdoor"},
                a="ua_SupplyTemp",
                b="ua_ReturnTemp",
                c="ua_OutdoorTemp",
            ),
            _board(
                "equipment",
                "flow",
                "Circulation",
                (650, 415, 295, 305),
                "ua_LoopFlow",
                running="ua_CircPumpRunning",
                adjust="ua_CircPumpSpeed",
            ),
            _board(
                "rows",
                "controls",
                "Controls",
                (965, 415, 295, 245),
                props={
                    "aName": "Heat pump",
                    "bName": "Circulation pump",
                    "cName": "Immersion heater",
                    "dName": "Automatic make-up",
                },
                a="ua_HeatPumpEnable",
                b="ua_CircPumpCmd",
                c="ua_ImmersionEnable",
                d="ua_AutoMakeup",
            ),
            *_rows(
                965, 680, 295, [("recipe", "board-preset", "Preset", "", {}, {"confirm": True})]
            ),
        ],
    )


def _board(
    plugin: str,
    name: str,
    label: str,
    box: tuple[int, int, int, int],
    tag: str = "",
    props: dict[str, Any] | None = None,
    **slots: str,
) -> dict[str, Any]:
    """A widget of the pack. `slots` name the further tags it reads or writes."""
    return _w(
        "custom",
        f"board-{name}",
        label,
        tag,
        box,
        plugin=f"board-{plugin}",
        props=props or {},
        binds={slot: {"from": "tag", "tag": bound} for slot, bound in slots.items()},
    )
