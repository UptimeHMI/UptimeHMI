"""The start window without its window: the form of a new server, starting parts and closing."""

import sys
import threading

import pytest

from station.client import one_window, start_panel
from station.client.server_setup import create_server, server_file
from station.client.start_page import SCRIPTS, page
from station.server.passwords import matches
from station.storage.files import load_json, save_json

FORM = {
    "host": "127.0.0.1",
    "port": "4188",
    "name": "admin",
    "password": "long-enough-password",
    "confirm": "long-enough-password",
}


@pytest.fixture
def panel(tmp_path, monkeypatch):
    monkeypatch.setattr(start_panel.webbrowser, "open", lambda url: pytest.fail("no browser here"))
    panel = start_panel.StartPanel(tmp_path)
    yield panel
    panel._stop_all()


@pytest.mark.parametrize(
    ("wrong", "message"),
    [
        ({"host": "203.0.113.9"}, "address"),
        ({"port": "0"}, "port"),
        ({"port": "70000"}, "port"),
        ({"port": "x"}, "port"),
        ({"password": "short", "confirm": "short"}, "14"),
        ({"confirm": "another-password"}, "do not match"),
    ],
)
def test_a_wrong_server_form_is_explained_and_not_stored(tmp_path, wrong, message):
    assert message in create_server(tmp_path, {**FORM, **wrong})
    assert not server_file(tmp_path).exists()


def test_a_server_is_set_up_once(tmp_path):
    assert create_server(tmp_path, FORM) is None
    held = load_json(server_file(tmp_path))
    assert held["port"] == 4188
    admin = held["accounts"]["admin"]
    assert admin["role"] == "admin" and matches(admin["passwordHash"], FORM["password"])
    assert FORM["password"] not in server_file(tmp_path).read_text(encoding="utf-8")
    assert "already" in create_server(tmp_path, {**FORM, "name": "other"})
    assert load_json(server_file(tmp_path)) == held


def test_the_page_is_complete():
    html = page()
    assert "/* style */" not in html and "/* scripts */" not in html
    assert "--primary" in html and "function askToLeave" in html
    assert len(SCRIPTS) == 6


def test_a_server_without_settings_does_not_start(panel):
    assert panel.start("server")["parts"]["server"] == {"running": False, "exit": None}


def test_a_part_runs_and_is_stopped(panel, monkeypatch):
    sleep = [sys.executable, "-c", "import time; time.sleep(60)"]
    monkeypatch.setattr(start_panel, "command", lambda *arguments: sleep)
    assert panel.start("plc-modbus")["parts"]["plc-modbus"]["running"]
    process = panel._running["plc-modbus"]
    assert not panel.stop("plc-modbus")["parts"]["plc-modbus"]["running"]
    assert process.poll() is not None


def test_the_browser_opens_when_the_server_answers(panel, monkeypatch, tmp_path):
    save_json(server_file(tmp_path), {"host": "127.0.0.1", "port": 4999})
    answers = iter([OSError(), b"authority"])

    def fetch(host, port, timeout):
        answer = next(answers)
        if isinstance(answer, OSError):
            raise answer
        return answer

    opened = []
    monkeypatch.setattr(start_panel.pairing, "fetch_authority", fetch)
    monkeypatch.setattr(panel, "open_server", lambda: opened.append(True))

    class Running:
        def poll(self):
            return None

    panel._show_server(Running())
    assert opened == [True]


def test_closing_asks_only_while_something_runs(panel, monkeypatch):
    asked = threading.Event()

    class Window:
        def evaluate_js(self, code):
            assert code == "askToLeave()"
            asked.set()

        def destroy(self):
            pass

    panel._window = Window()
    monkeypatch.setattr(one_window, "windows_is_shutting_down", lambda: False)
    assert panel._closing() is None
    monkeypatch.setattr(panel, "_busy", lambda: True)
    assert panel._closing() is False
    assert asked.wait(5)
    monkeypatch.setattr(one_window, "windows_is_shutting_down", lambda: True)
    assert panel._closing() is None
    monkeypatch.setattr(one_window, "windows_is_shutting_down", lambda: False)
    panel.leave()
    assert panel._closing() is None


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_only_one_start_window_per_data_folder(tmp_path):
    first = one_window.claim(tmp_path)
    assert first is not None
    assert one_window.claim(tmp_path) is None
    assert one_window.claim(tmp_path / "other") is not None
