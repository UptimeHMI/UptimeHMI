"""The calm page of the hot-water demo plant, drawn with the widgets of the `calm` pack."""

from typing import Any

from station.plant_demo.build import _cells, _page, _rows, _style, _trend, _w


def glance() -> dict[str, Any]:
    """Read it from across the room: is the water right, is the plant running, does anything need a hand?"""
    figure, zones = (20, 90, 360, 200), (400, 90, 860, 200)
    tank = {"watch": "both", "low": 40, "high": 65}
    target = {"binds": {"target": {"from": "tag", "tag": "ua_TempSetpoint"}}}
    return _page(
        "glance",
        "At a glance",
        [
            _calm("calm-figure", "glance-temp", "Hot water", "ua_TankTemp", figure, tank, **target),
            _calm(
                "calm-zones",
                "glance-zones",
                "Tank temperature",
                "ua_TankTemp",
                zones,
                tank,
                **target,
            ),
            *_meters(),
            _history(),
            _w("alarmlist", "glance-alarms", "Needs you", "", (650, 530, 295, 190), maxRows=3),
            *_controls(),
        ],
    )


def _meters() -> list[dict[str, Any]]:
    heat, cop, flow, level = _cells(20, 310, 1240, 200, 4)
    return [
        _calm(
            "calm-meter",
            "glance-heat",
            "Heat pump",
            "ua_HeatPumpPower",
            heat,
            {"look": "dark"},
            binds={"running": {"from": "tag", "tag": "ua_HeatPumpRunning"}},
        ),
        _calm(
            "calm-meter",
            "glance-cop",
            "COP",
            "ua_Cop",
            cop,
            {"decimals": 2, "watch": "low", "low": 3},
        ),
        _calm(
            "calm-meter",
            "glance-flow",
            "Loop flow",
            "ua_LoopFlow",
            flow,
            {},
            binds={"running": {"from": "tag", "tag": "ua_CircPumpRunning"}},
        ),
        _calm(
            "calm-meter",
            "glance-level",
            "Tank level",
            "ua_TankLevel",
            level,
            {"decimals": 0, "watch": "low", "low": 25},
        ),
    ]


def _history() -> dict[str, Any]:
    """The large reading already shows the value, so the trend keeps its own small."""
    trend = _trend("glance-trend", "Last 60 minutes", "ua_TankTemp", (20, 530, 610, 190), 60)
    return trend | {"style": _style(valueSize="sm")}


def _controls() -> list[dict[str, Any]]:
    return _rows(
        965,
        530,
        295,
        [
            ("setpoint", "glance-setpoint", "Setpoint", "ua_TempSetpoint"),
            ("toggle", "glance-hp", "Heat pump", "ua_HeatPumpEnable"),
            ("toggle", "glance-circ", "Circulation", "ua_CircPumpCmd"),
            ("recipe", "glance-preset", "Preset", "", {}, {"confirm": True}),
        ],
    )


def _calm(
    plugin: str,
    wid: str,
    label: str,
    tag: str,
    box: tuple[int, int, int, int],
    props: dict[str, Any],
    **extra: Any,
) -> dict[str, Any]:
    """Only the meter cards have a surface; the large readings above them stand on the page itself."""
    look = _style(radius=18) if plugin == "calm-meter" else _style(stroke="transparent")
    return _w("custom", wid, label, tag, box, look, plugin=plugin, props=props, **extra)
