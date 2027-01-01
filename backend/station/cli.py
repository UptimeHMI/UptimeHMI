"""Command-line entry points: uptimehmi-station, uptimehmi-projects and uptimehmi-hub."""

import json
import logging
import os
import sys
from collections.abc import Callable
from pathlib import Path

from station.server.config import WebConfig, web_config
from station.server.web import Service
from station.widgets.sync import sync_shared


def _configured[T](build: Callable[[], T]) -> T:
    try:
        return build()
    except (ValueError, RuntimeError, OSError) as error:
        sys.exit(f"UptimeHMI: {error}")


def _logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # The projects supervisor forwards every panel request; per-request lines would drown the log.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def station() -> None:
    from station.runtime.app import create_station_app
    from station.sync.config import station_config

    _logging()
    sync_shared()
    config = _configured(lambda: web_config(os.environ))
    setup = _configured(lambda: station_config(os.environ))
    Path(setup.directory).mkdir(parents=True, exist_ok=True)
    app = create_station_app(
        str(Path(setup.directory) / "station.sqlite"),
        accounts=config.accounts,
        tls=config.tls,
        station_id=setup.station_id,
        sync=setup.sync,
    )

    def end_streams() -> bool:
        app.state.runtime.end_streams()
        return True

    scheme = "https" if config.tls else "http"
    print(f"UptimeHMI · simulation + optional OPC UA · {scheme}://{config.host}:{config.port}")
    print(
        "Named accounts enabled"
        if config.accounts
        else "Local demo · automatic engineer access · do not forward this port"
    )
    Service(app, config, before_exit=end_streams).run()


def projects(accounts_file: Path | None = None) -> None:
    """`accounts_file` receives account changes made in Users & roles. Without it and without accounts
    in the environment, `data/accounts.json` does."""
    from station.plant_demo.seed import first_start
    from station.server.account_file import hash_passwords
    from station.server.projects import create_projects_app
    from station.server.usage_ping import PING_URL

    _logging()
    sync_shared()
    settings = dict(os.environ)
    if accounts_file is None and not settings.get("UPTIME_HMI_ACCOUNTS"):
        # Users made on the page are kept here. Accounts from the environment stay in charge.
        accounts_file = Path("data") / "accounts.json"
        if accounts_file.is_file():
            hash_passwords(accounts_file)
            held = json.loads(accounts_file.read_text(encoding="utf-8"))
            settings["UPTIME_HMI_ACCOUNTS"] = json.dumps(held["accounts"])
    config = _configured(lambda: web_config(settings, managed=True))
    directory = Path("data") / "projects"
    if os.environ.get("UPTIME_HMI_DEMO_PROJECT", "1") != "0":
        first_start(directory)
    app = _configured(
        lambda: create_projects_app(
            directory,
            accounts=config.accounts,
            tls=config.tls,
            endpoints=os.environ.get("UPTIME_HMI_PROJECT_ENDPOINTS"),
            accounts_file=accounts_file,
            resume=os.environ.get("UPTIME_HMI_RESUME_PROJECTS", "1") != "0",
            ping_url=PING_URL if os.environ.get("UPTIME_HMI_USAGE_PING", "1") != "0" else None,
        )
    )
    scheme = "https" if config.tls else "http"
    print(f"UptimeHMI Projects · {scheme}://{config.host}:{config.port}/projects")
    print(
        "Named accounts enabled"
        if config.accounts
        else "Local engineer access · do not forward this port"
    )
    if app.state.usage_ping.enabled:
        print(
            "Usage ping on: version and running time, every 2 hours. Turn it off under Usage ping"
        )
    Service(app, config, before_exit=app.state.manager.end_streams).run()


def hub() -> None:
    from station.sync.config import hub_config
    from station.sync.hub import create_hub_app

    _logging()
    config = _configured(lambda: hub_config(os.environ))
    Path("data").mkdir(exist_ok=True)
    app = create_hub_app("data/hub.sqlite", config.tokens, config.password, tls=bool(config.cert))
    scheme = "https" if config.cert else "http"
    print(f"UptimeHMI · read-only monitor · {scheme}://{config.host}:{config.port}")
    Service(app, WebConfig(config.host, config.port, None, config.cert, config.key)).run()
