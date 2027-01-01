import asyncio
import json
import socket
import threading
import time
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from typing import Any

import httpx
import pytest

from station.server.web import Service

ENGINEER = {"role": "engineer", "name": "A", "local": False}
OPERATOR = {"role": "operator", "name": "B", "local": False}
VIEWER = {"role": "viewer", "name": "Pat", "local": False}


class Loop:
    """An event loop on a background thread; tests submit coroutines to it and block on the result."""

    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self._thread.start()

    def run[T](self, work: Awaitable[T], timeout: float = 30) -> T:
        return asyncio.run_coroutine_threadsafe(work, self.loop).result(timeout)  # type: ignore[arg-type]

    def call[T](self, function: Callable[[], T]) -> T:
        async def wrapped() -> T:
            return function()

        return self.run(wrapped())

    def close(self) -> None:
        self.loop.call_soon_threadsafe(self.loop.stop)
        self._thread.join(10)
        self.loop.close()


@pytest.fixture
def loop() -> Iterator[Loop]:
    runner = Loop()
    yield runner
    runner.close()


class Served:
    def __init__(self, app: Any, port: int = 0) -> None:
        self.app = app
        self.loop = Loop()
        self.server = Service(app, host="127.0.0.1", port=port)
        self._done = asyncio.run_coroutine_threadsafe(self.server.serve(), self.loop.loop)
        deadline = time.monotonic() + 10
        while not self.server.started:
            if self._done.done():
                self._done.result()
                raise RuntimeError("Server exited during startup")
            if time.monotonic() > deadline:
                raise TimeoutError("Server did not start")
            time.sleep(0.01)
        self.origin = f"http://127.0.0.1:{self.server.bound_port}"
        self.http = httpx.Client(base_url=self.origin, timeout=10)

    def get(self, path: str, cookie: str = "", **headers: str) -> httpx.Response:
        return self.http.get(path, headers={"cookie": cookie, **headers})

    def post(self, path: str, body: Any, cookie: str = "", **headers: str) -> httpx.Response:
        return self.http.post(
            path,
            content=json.dumps(body),
            headers={
                "origin": self.origin,
                "content-type": "application/json",
                "cookie": cookie,
                **headers,
            },
        )

    def events(self, path: str, cookie: str = "") -> Events:
        return Events(self.http, path, cookie)

    def close(self) -> None:
        if self._done.done():
            return
        self.http.close()
        self.server.stop()
        self._done.result(20)
        self.loop.close()


@contextmanager
def serve(app: Any, port: int = 0) -> Iterator[Served]:
    served = Served(app, port)
    try:
        yield served
    finally:
        served.close()


class Events:
    """Reads a server-sent event stream frame by frame."""

    def __init__(self, http: httpx.Client, path: str, cookie: str = "") -> None:
        self._context = http.stream(
            "GET", path, headers={"cookie": cookie}, timeout=httpx.Timeout(10, read=15)
        )
        self.response = self._context.__enter__()
        assert self.response.status_code == 200
        self._chunks = self.response.iter_text()
        self._buffer = ""

    def frame(self) -> str:
        while "\n\n" not in self._buffer:
            try:
                self._buffer += next(self._chunks)
            except StopIteration:
                raise AssertionError("Unexpected end of feed") from None
        frame, self._buffer = self._buffer.split("\n\n", 1)
        return frame

    def read(self, name: str, accept: Callable[[Any], bool] = lambda _: True) -> Any:
        prefix = f"event: {name}\ndata: "
        while True:
            frame = self.frame()
            if frame.startswith(prefix):
                data = json.loads(frame[len(prefix) :])
                if accept(data):
                    return data

    def close(self) -> None:
        self._context.__exit__(None, None, None)


def wait_for(check: Callable[[], Any], timeout: float = 5, interval: float = 0.05) -> None:
    """Retry an assertion until it passes or the timeout elapses."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            check()
            return
        except AssertionError, PermissionError:  # Windows refuses to read a file being replaced.
            if time.monotonic() > deadline:
                raise
            time.sleep(interval)


def cookie_of(response: httpx.Response) -> str:
    return response.headers["set-cookie"].split(";")[0]


def equal(actual: Any, expected: Any, message: str = "") -> None:
    """An assertion that fits in a lambda, for `wait_for`."""
    assert actual == expected, message or f"{actual!r} != {expected!r}"


def spare_port() -> int:
    """A port on this PC that nothing uses at the moment."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def password_in(listed: str, name: str) -> str:
    """The password an account list was written with; the accounts made from it hold only its hash."""
    return json.loads(listed)[name]["password"]
