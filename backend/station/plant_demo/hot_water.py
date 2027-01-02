"""Hot-water and heat-pump demo plant: its tags, automation, alarms and reports."""

from typing import Any

from station.plant_demo import hot_water_pages as pages
from station.plant_demo.build import (
    ENDPOINTS,
    _bool,
    _calc,
    _layout,
    _level,
    _log,
    _num,
    _preset,
    _script,
    _state,
    _write,
)
from station.plant_demo.hot_water_board import board
from station.plant_demo.hot_water_dashboard import dashboard
from station.plant_demo.hot_water_glance import glance


def hot_water() -> dict[str, Any]:
    tags = [
        _num("TankTemp", "Tank temperature", "°C", 10, 90),
        _num("TankLevel", "Tank level", "%", 0, 100),
        _num("SupplyTemp", "Supply temperature", "°C", 10, 90),
        _num("ReturnTemp", "Return temperature", "°C", 10, 90),
        _num("LoopFlow", "Loop flow", "L/min", 0, 40),
        _num("TapDemand", "Tap demand", "L/min", 0, 20),
        _num("OutdoorTemp", "Outdoor temperature", "°C", -15, 35),
        _num("HeatPumpPower", "Heat pump output", "kW", 0, 12),
        _num("Cop", "Heat pump COP", "", 0, 6),
        _bool("HeatPumpRunning", "Heat pump running"),
        _bool("CircPumpRunning", "Circulation pump running"),
        _bool("ImmersionOn", "Immersion heater on"),
        _bool("MakeupValveOpen", "Make-up valve open"),
        _bool("LowLevel", "Low level switch"),
        _bool("OverTemp", "Over-temperature switch"),
        _num("TempSetpoint", "Tank setpoint", "°C", 35, 65, True),
        _num("Hysteresis", "Hysteresis", "K", 1, 10, True),
        _bool("HeatPumpEnable", "Heat pump enable", True),
        _bool("CircPumpCmd", "Circulation pump command", True),
        _num("CircPumpSpeed", "Circulation pump speed", "%", 0, 100, True),
        _bool("ImmersionEnable", "Immersion heater enable", True),
        _bool("AutoMakeup", "Automatic make-up", True),
    ]
    layout = [
        pages.overview(),
        dashboard(),
        glance(),
        board(),
        pages.controls(),
        pages.trends(),
        pages.alarms(),
    ]
    return {
        "name": "Hot water & heat pump",
        "recipes": [
            _preset("Eco", TempSetpoint=45, Hysteresis=6, CircPumpSpeed=40, ImmersionEnable=False),
            _preset(
                "Comfort", TempSetpoint=55, Hysteresis=4, CircPumpSpeed=60, ImmersionEnable=False
            ),
            _preset(
                "Legionella boost",
                TempSetpoint=65,
                Hysteresis=2,
                CircPumpSpeed=80,
                ImmersionEnable=True,
            ),
        ],
        "opc": {"endpoint": ENDPOINTS["hot-water"], "tags": tags},
        "layout": _layout("Hot water & heat pump", ENDPOINTS["hot-water"], layout),
        "program": {
            "name": "Circulation flush",
            "steps": [
                {"kind": "write", "tag": "ua_CircPumpCmd", "value": True},
                {"kind": "write", "tag": "ua_CircPumpSpeed", "value": 100},
                {"kind": "until", "tag": "ua_LoopFlow", "op": ">=", "value": 10, "timeout": 30},
                {"kind": "wait", "seconds": 60},
                {"kind": "write", "tag": "ua_CircPumpSpeed", "value": 60},
            ],
        },
        "alarms": [
            _level(
                "tank-temp-hihi",
                "Tank temperature HiHi",
                "ua_TankTemp",
                "hihi",
                75,
                3,
                "critical",
                notify=True,
            ),
            _level(
                "tank-temp-hi", "Tank temperature high", "ua_TankTemp", "high", 65, 3, "warning"
            ),
            _level(
                "tank-temp-lo",
                "Tank temperature low",
                "ua_TankTemp",
                "low",
                40,
                2,
                "info",
                onDelayMs=120_000,
            ),
            _level("tank-level-lolo", "Tank level LoLo", "ua_TankLevel", "lolo", 15, 5, "critical"),
            _level("tank-level-lo", "Tank level low", "ua_TankLevel", "low", 25, 5, "warning"),
            _state("low-level", "Low level switch tripped", "ua_LowLevel", "critical"),
            _state("over-temp", "Over-temperature switch tripped", "ua_OverTemp", "critical"),
            _level(
                "return-temp-lo",
                "Return low (legionella risk)",
                "ua_ReturnTemp",
                "low",
                35,
                2,
                "warning",
                onDelayMs=60_000,
            ),
        ],
        "virtualTags": [
            _calc(
                "calc_loop_dt",
                "Loop temperature difference",
                "K",
                -10,
                40,
                "ua_SupplyTemp - ua_ReturnTemp",
                1,
            ),
            _calc("calc_heat_kw", "Heat output", "kW", 0, 12, "ua_HeatPumpPower", 2),
            _calc(
                "calc_elec_kw",
                "Electrical input",
                "kW",
                0,
                12,
                "ua_Cop > 0 ? ua_HeatPumpPower / ua_Cop : 0",
                2,
            ),
            _calc(
                "calc_tank_kwh",
                "Stored tank energy",
                "kWh",
                0,
                20,
                "200 * 4.186 * (ua_TankTemp - 10) / 3600",
                2,
            ),
        ],
        "scripts": [
            _script(
                "legionella-boost",
                "Legionella boost",
                {"kind": "schedule", "time": "02:00"},
                [
                    _log("Legionella boost: immersion heater on"),
                    _write("ua_ImmersionEnable", "true"),
                    {"kind": "delay", "ms": 60_000},
                    _write("ua_ImmersionEnable", "false"),
                    _log("Legionella boost finished: immersion heater off"),
                ],
            ),
            _script(
                "loop-cold",
                "Loop cold",
                {"kind": "rising", "expression": "ua_ReturnTemp < 40"},
                [
                    _write("ua_CircPumpSpeed", "100"),
                    _log("Return below 40 °C: circulation pump speed set to 100 %"),
                ],
            ),
        ],
        "reports": [
            {
                "id": "daily-energy",
                "name": "Daily energy & temperatures",
                "tags": [
                    "ua_TankTemp",
                    "ua_SupplyTemp",
                    "ua_ReturnTemp",
                    "ua_HeatPumpPower",
                    "ua_Cop",
                ],
                "period": "day",
                "sections": ["summary", "alarms", "trend"],
                "schedule": "daily",
                "at": "06:00",
                "retention": 14,
            }
        ],
    }
