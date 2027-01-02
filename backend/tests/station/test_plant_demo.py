import asyncio
import json
import sqlite3
from itertools import pairwise

import pytest

from station import plant_demo
from station.automation.virtual_tags import evaluate_virtual
from station.core.expressions import parse_expression
from station.core.project import parse_project
from station.server.projects import Manager

WRITABLE = {
    "hot-water": {
        "ua_TempSetpoint",
        "ua_Hysteresis",
        "ua_HeatPumpEnable",
        "ua_CircPumpCmd",
        "ua_CircPumpSpeed",
        "ua_ImmersionEnable",
        "ua_AutoMakeup",
    },
}
PRESETS = {
    "hot-water": ["Eco", "Comfort", "Legionella boost"],
}
INPUTS = ("toggle", "setpoint", "slider", "button", "dropdown", "segmented", "stepper")


def _saved(directory, project_id):
    db = sqlite3.connect(directory / project_id / "station.sqlite")
    try:
        project = json.loads(
            db.execute("SELECT payload FROM settings WHERE key = 'project'").fetchone()[0]
        )
        actions = [row[0] for row in db.execute("SELECT action FROM entries")]
    finally:
        db.close()
    return project, actions


def _references(project):
    """Every tag ID the project's screens, alarms, reports, virtual tags, scripts and sequence read or write."""
    layout = project["layout"]
    bodies = [*layout["pages"], *([layout["template"]] if layout["template"] else [])]
    widgets = [widget for body in bodies for widget in body["widgets"]]
    refs = {widget["tag"] for widget in widgets} - {""}
    refs |= {bar["tag"] for widget in widgets for bar in widget.get("bars", [])}
    refs |= {
        ref
        for widget in widgets
        if widget["style"]["expression"]
        for ref in parse_expression(widget["style"]["expression"]).refs
    }
    refs |= {rule["tag"] for rule in project["alarms"]}
    refs |= {tag for report in project["reports"] for tag in report["tags"]}
    refs |= {
        ref for tag in project["virtualTags"] for ref in parse_expression(tag["expression"]).refs
    }
    refs |= {step["tag"] for step in project["program"]["steps"] if "tag" in step}

    def actions(items):
        for action in items:
            if "tag" in action:
                refs.add(action["tag"])
            if "expression" in action:
                refs.update(parse_expression(action["expression"]).refs)
            actions(action.get("do", []))
            actions(action.get("else", []))

    for script in project["scripts"]:
        trigger = script["trigger"]
        refs.update([trigger["tag"]] if "tag" in trigger else [])
        refs.update(parse_expression(trigger["expression"]).refs if "expression" in trigger else [])
        actions(script["actions"])
    return refs


def _overlap(a, b):
    return (
        a["x"] < b["x"] + b["w"]
        and b["x"] < a["x"] + a["w"]
        and a["y"] < b["y"] + b["h"]
        and b["y"] < a["y"] + a["h"]
    )


def test_seeds_exactly_one_project_that_validates_and_binds_only_plc_and_calc_tags(tmp_path):
    assert plant_demo.seed(tmp_path) == []
    assert [item.name for item in tmp_path.iterdir() if item.is_dir()] == ["hot-water"]
    manager = Manager(tmp_path, json.dumps(plant_demo.ENDPOINTS))
    try:
        assert list(manager.entries) == ["hot-water"]
        assert all(entry.saved and not entry.error for entry in manager.entries.values())
        assert manager.approved("hot-water")[-1] == plant_demo.ENDPOINTS["hot-water"]
    finally:
        asyncio.run(manager.close())
    for project_id, build in plant_demo.PLANTS.items():
        project, actions = _saved(tmp_path, project_id)
        assert parse_project(project) == project == parse_project(build())
        assert "Published project" in actions and actions.count("Allowed PLC writes") == len(
            WRITABLE[project_id]
        )
        assert project["opc"]["endpoint"] == plant_demo.ENDPOINTS[project_id]
        assert {tag["id"] for tag in project["opc"]["tags"] if tag["writable"]} == WRITABLE[
            project_id
        ]
        known = {tag["id"] for tag in project["opc"]["tags"]} | {
            tag["id"] for tag in project["virtualTags"]
        }
        refs = _references(project)
        assert refs <= known, refs - known
        assert all(ref.startswith(("ua_", "calc_")) for ref in refs)
        assert [preset["name"] for preset in project["recipes"]] == PRESETS[project_id]
        # PLC presets only: they write writable demo tags and never the built-in simulator.
        assert all(
            preset["values"].keys() <= WRITABLE[project_id] and "target" not in preset
            for preset in project["recipes"]
        )
        assert not any(script["enabled"] for script in project["scripts"])
        assert len(project["reports"]) == 1


def test_screens_are_tidy_on_1280_by_800(tmp_path):
    for project_id, build in plant_demo.PLANTS.items():
        layout = parse_project(build())["layout"]
        chrome = layout["template"]["widgets"]
        # The panel's page tabs navigate, so the drawing carries no second set of page links.
        assert not [w for w in chrome if w["kind"] == "nav"]
        for page in layout["pages"]:
            assert (page["width"], page["height"], page["useTemplate"]) == (1280, 800, True)
            # Frames group widgets and pipes run behind equipment; everything else gets its own space.
            solid = [w for w in page["widgets"] if w["kind"] not in ("rect", "pipe")]
            assert all(not _overlap(w, c) for w in page["widgets"] for c in chrome), (
                project_id,
                page["id"],
            )
            clashes = [
                (a["id"], b["id"])
                for i, a in enumerate(solid)
                for b in solid[i + 1 :]
                if _overlap(a, b)
            ]
            assert not clashes, (project_id, page["id"], clashes)
            # Everything sits between the header and footer rules with a 20 px margin.
            assert all(
                20 <= w["x"]
                and w["x"] + w["w"] <= 1260
                and plant_demo.TOP <= w["y"]
                and w["y"] + w["h"] <= plant_demo.BOTTOM
                for w in page["widgets"]
            ), (project_id, page["id"])
            assert all(
                w["style"]["variant"] == "compact"
                for w in page["widgets"]
                if w["kind"] in (*INPUTS, "led", "recipe") and w["kind"] != "button"
            )
        controls = next(page for page in layout["pages"] if page["id"] == "controls")["widgets"]
        # Every writable tag has a control on the Controls page.
        assert {w["tag"] for w in controls if w["kind"] in INPUTS} == WRITABLE[project_id]
        assert not [
            w for w in controls if w["kind"] == "reading" and w["tag"] in WRITABLE[project_id]
        ]


def test_heating_circuit_pipes_end_in_equipment():
    widgets = next(
        page for page in plant_demo.hot_water()["layout"]["pages"] if page["id"] == "overview"
    )["widgets"]
    equipment = [
        w for w in widgets if w["kind"] in ("heatpump", "buffertank", "inlinepump", "radiator")
    ]
    pipes = [w for w in widgets if w["kind"] == "pipe"]
    assert len(pipes) == 5
    for pipe in pipes:
        for px, py in (pipe["points"][0], pipe["points"][-1]):
            x, y = pipe["x"] + px, pipe["y"] + py
            assert any(
                e["x"] <= x <= e["x"] + e["w"] and e["y"] <= y <= e["y"] + e["h"] for e in equipment
            ), pipe["id"]
        # Orthogonal runs only.
        assert all(a[0] == b[0] or a[1] == b[1] for a, b in pairwise(pipe["points"])), pipe["id"]


def test_heating_circuit_holds_only_equipment_pipes_and_lamps():
    """States and readings render inside each symbol's own box, so nothing else floats between the pipes."""
    widgets = next(
        page for page in plant_demo.hot_water()["layout"]["pages"] if page["id"] == "overview"
    )["widgets"]
    frame = next(w for w in widgets if w["id"] == "frame-circuit")
    inside = [w for w in widgets if w is not frame and _overlap(w, frame)]
    assert {w["kind"] for w in inside} == {
        "pipe",
        "heatpump",
        "buffertank",
        "inlinepump",
        "radiator",
        "led",
    }
    assert all(w["style"]["variant"] == "compact" for w in inside if w["kind"] == "led")


SPARKLINES = {
    ("hot-water", "overview"): {"tank-temp", "loop-flow", "hp-power"},
    ("hot-water", "controls"): {"fb-tank-temp", "fb-cop"},
}


def test_key_values_are_stat_cards_with_sparklines():
    for project_id, build in plant_demo.PLANTS.items():
        for page in parse_project(build())["layout"]["pages"]:
            widgets = page["widgets"]
            sparks = {w["id"] for w in widgets if w["style"].get("sparkline")}
            assert sparks == SPARKLINES.get((project_id, page["id"]), set()), (
                project_id,
                page["id"],
            )
            assert all(
                w["kind"] == "reading" and w["style"]["variant"] == "card"
                for w in widgets
                if w["id"] in sparks
            )
            # Stat cards in one band share a height, so their values line up.
            cards = [
                w for w in widgets if w["kind"] == "reading" and w["style"]["variant"] == "card"
            ]
            for card in cards:
                band = [w for w in cards if w["y"] + w["h"] == card["y"] + card["h"]]
                assert len({w["h"] for w in band}) == 1, (project_id, page["id"], card["id"])
            # Display options stay automatic, so the cards scale their values with their size.
            assert not [w for w in cards if {"valueSize", "decimals", "font"} & w["style"].keys()]


def test_hot_water_dashboard_follows_the_heat():
    layout = parse_project(plant_demo.hot_water())["layout"]
    assert "theme" not in layout
    widgets = next(page for page in layout["pages"] if page["id"] == "dashboard")["widgets"]
    trend = next(w for w in widgets if w["kind"] == "trend")
    assert trend["tag"] == "ua_TankTemp"
    assert trend["w"] * trend["h"] == max(w["w"] * w["h"] for w in widgets)
    frames = sorted((w for w in widgets if w["id"].startswith("dash-frame-")), key=lambda w: w["x"])
    assert [w["label"] for w in frames] == ["Heat pump", "Buffer tank", "Heating loop", "Settings"]
    kinds = {w["id"]: w["kind"] for w in widgets}
    assert {wid: kinds[wid] for wid in ("dash-setpoint", "dash-circ-speed", "dash-preset")} == {
        "dash-setpoint": "setpoint",
        "dash-circ-speed": "slider",
        "dash-preset": "recipe",
    }
    assert {"tank", "led", "toggle", "alarmlist"} <= set(kinds.values())


def test_hot_water_glance_page_uses_the_calm_widgets():
    project = parse_project(plant_demo.hot_water())
    widgets = next(p for p in project["layout"]["pages"] if p["id"] == "glance")["widgets"]
    calm = {w["id"]: w for w in widgets if w["kind"] == "custom"}
    assert {w["plugin"] for w in calm.values()} == {"calm-figure", "calm-zones", "calm-meter"}
    tags = {tag["id"]: tag["type"] for tag in project["opc"]["tags"]}
    bound = {name: bind["tag"] for w in calm.values() for name, bind in w.get("binds", {}).items()}
    assert set(bound) == {"target", "running"}
    assert all(tags[w["tag"]] == "number" for w in calm.values())
    # The limits on the page are the limits of the alarms, so the two never disagree.
    alarms = {rule["id"]: rule["threshold"] for rule in project["alarms"] if "threshold" in rule}
    assert calm["glance-temp"]["props"]["high"] == alarms["tank-temp-hi"]
    assert calm["glance-level"]["props"]["low"] == alarms["tank-level-lo"]


def test_hot_water_board_uses_every_board_widget():
    project = parse_project(plant_demo.hot_water())
    widgets = next(p for p in project["layout"]["pages"] if p["id"] == "board")["widgets"]
    board = {w["id"]: w for w in widgets if w["kind"] == "custom"}
    kinds = {"board-main", "board-vessel", "board-equipment", "board-rows"}
    assert {w["plugin"] for w in board.values()} == kinds
    tags = {tag["id"]: tag for tag in project["opc"]["tags"]}
    binds = {
        (w["id"], name): bind["tag"] for w in board.values() for name, bind in w["binds"].items()
    }
    assert set(binds.values()) <= set(tags)
    writes = {"target", "adjust"}
    assert all(tags[tag]["writable"] for (_, name), tag in binds.items() if name in writes)
    assert all(tags[bind["tag"]]["writable"] for bind in board["board-controls"]["binds"].values())
    # The limits on the page are the limits of the alarms, so the two never disagree.
    alarms = {rule["id"]: rule["threshold"] for rule in project["alarms"] if "threshold" in rule}
    assert board["board-temp"]["props"]["low"] == alarms["tank-temp-lo"]
    assert board["board-temp"]["props"]["high"] == alarms["tank-temp-hi"]
    assert board["board-level"]["props"]["low"] == alarms["tank-level-lo"]


def test_demo_controls_use_the_new_inputs():
    pages = parse_project(plant_demo.hot_water())["layout"]["pages"]
    controls = next(page for page in pages if page["id"] == "controls")
    hot = {w["id"]: w for w in controls["widgets"]}
    assert hot["hysteresis"]["step"] == 0.5
    assert [o["value"] for o in hot["circ-speed-sp"]["options"]] == [0, 40, 60, 80, 100]


def test_virtual_tags_guard_their_divisions():
    hot = plant_demo.hot_water()["virtualTags"]
    values = {
        "ua_SupplyTemp": 55,
        "ua_ReturnTemp": 45,
        "ua_HeatPumpPower": 8,
        "ua_Cop": 0,
        "ua_TankTemp": 55,
    }
    assert evaluate_virtual(hot, values) == {
        "calc_loop_dt": 10,
        "calc_heat_kw": 8,
        "calc_elec_kw": 0,
        "calc_tank_kwh": 10.47,
    }
    assert evaluate_virtual(hot, {**values, "ua_Cop": 4})["calc_elec_kw"] == 2


def test_reset_replaces_every_project_and_touches_nothing_else(tmp_path):
    projects, outside = tmp_path / "projects", tmp_path / "keep"
    outside.mkdir()
    (outside / "station.sqlite").write_text("not a project")
    manager = Manager(projects)
    for project_id in ("canvas-demo", "filling", "hot-water"):
        manager.create(project_id, f"Old {project_id}")
    asyncio.run(manager.close())
    (projects / "notes.txt").write_text("keep me")
    (projects / ".creating-x").mkdir()

    with pytest.raises(RuntimeError, match="Already exists: hot-water"):
        plant_demo.seed(projects)
    assert _saved(projects, "hot-water")[0]["name"] == "Old hot-water"

    assert plant_demo.seed(projects, reset=True) == ["canvas-demo", "filling", "hot-water"]
    assert [item.name for item in projects.iterdir() if item.is_dir()] == ["hot-water"]
    assert _saved(projects, "hot-water")[0]["name"] == "Hot water & heat pump"
    assert (projects / "notes.txt").read_text() == "keep me"
    assert (outside / "station.sqlite").read_text() == "not a project"


def test_a_new_installation_gets_the_demo_once_and_a_deleted_one_stays_deleted(tmp_path):
    projects = tmp_path / "data" / "projects"
    plant_demo.first_start(projects)
    manager = Manager(projects)
    try:
        assert list(manager.entries) == ["hot-water"]
        asyncio.run(manager.delete(manager.entries["hot-water"]))
    finally:
        asyncio.run(manager.close())
    plant_demo.first_start(projects)
    assert not (projects / "hot-water").exists()


def test_a_server_that_ran_before_does_not_get_the_demo(tmp_path):
    asyncio.run(Manager(tmp_path).close())
    plant_demo.first_start(tmp_path)
    assert [item.name for item in tmp_path.iterdir() if item.is_dir()] == []


def test_the_server_starts_without_the_demo_when_it_cannot_be_created(tmp_path, monkeypatch):
    def full(*_):
        raise OSError("disk full")

    monkeypatch.setattr(Manager, "create", full)
    plant_demo.first_start(tmp_path)
    assert not (tmp_path / "hot-water").exists()


def test_refuses_while_the_projects_server_owns_the_directory(tmp_path, capsys):
    manager = Manager(tmp_path)
    try:
        manager.create("filling", "Filling")
        with pytest.raises(RuntimeError, match="already in use"):
            plant_demo.seed(tmp_path, reset=True)
        with pytest.raises(SystemExit, match="already in use"):
            plant_demo.main(["--data", str(tmp_path), "--reset"])
        assert sorted(item.name for item in tmp_path.iterdir() if item.is_dir()) == ["filling"]
    finally:
        asyncio.run(manager.close())
    plant_demo.main(["--data", str(tmp_path), "--reset"])
    out = capsys.readouterr().out
    assert "Removed projects: filling" in out
    assert all(endpoint in out for endpoint in plant_demo.ENDPOINTS.values())
    assert "UPTIME_HMI_PROJECT_ENDPOINTS" not in out
    assert "--plant heating" in out


def test_demo_screens_start_without_a_translation():
    for build in plant_demo.PLANTS.values():
        assert "translations" not in parse_project(build())["layout"]


def test_every_page_restacks_on_tablets_and_phones():
    for build in plant_demo.PLANTS.values():
        pages = parse_project(build())["layout"]["pages"]
        assert {page["scaling"] for page in pages} == {"reflow"}
