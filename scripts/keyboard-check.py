#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Keyboard and focus checks for the example site (headless Chromium).

The script drives a real browser through the Chrome DevTools Protocol and
verifies the interactive parts of the accessibility baseline:

* the first key press reaches the skip link and the link becomes visible
* the skip link moves the focus to the main landmark
* every focusable element shows a visible focus indicator
* the focus order follows the order of the document
* there is no keyboard trap: the focus can leave the page again
* the focus indicator keeps a contrast of at least 3:1 in all colour schemes

The script only needs Python 3 and a Chromium or Chrome binary. If no browser
is installed, the checks are skipped (exit code 0) instead of failing.

Usage::

    python3 scripts/keyboard-check.py [BUILD_DIR]
"""

from __future__ import annotations

import base64
import functools
import http.server
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE_SITE = os.path.join(REPO_ROOT, "exampleSite")

BROWSERS = ["chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome"]

# Pages that cover the different templates of the theme.
PAGES = [
    ("front page", "/"),
    ("post with table of contents", "/posts/neighbourhood-watch/"),
    ("post with glossary and share links", "/posts/public-transport-campaign/"),
    ("section list", "/posts/"),
    ("taxonomy list", "/tags/"),
    ("taxonomy terms", "/categories/"),
    ("easy language list", "/easy/"),
    ("easy language article", "/easy/night-bus-simple/"),
    ("static page", "/about/"),
]

SCHEMES = ["light", "dark", "high-contrast"]


# --------------------------------------------------------------------------
# A very small WebSocket client – the standard library has no WebSocket.
# --------------------------------------------------------------------------
class WebSocket:
    def __init__(self, url: str):
        if not url.startswith("ws://"):
            raise ValueError(f"unsupported websocket url: {url}")
        rest = url[len("ws://"):]
        hostport, _, path = rest.partition("/")
        host, _, port = hostport.partition(":")
        self.socket = socket.create_connection((host, int(port or 80)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        handshake = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {hostport}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.socket.sendall(handshake.encode())
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            chunk = self.socket.recv(4096)
            if not chunk:
                raise EOFError("the browser closed the connection")
            buffer += chunk
        if b" 101 " not in buffer.split(b"\r\n")[0]:
            raise ConnectionError(f"websocket handshake failed: {buffer[:120]!r}")
        self.buffer = buffer.split(b"\r\n\r\n", 1)[1]

    def _read(self, count: int) -> bytes:
        while len(self.buffer) < count:
            chunk = self.socket.recv(65536)
            if not chunk:
                raise EOFError("the browser closed the connection")
            self.buffer += chunk
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def send(self, text: str) -> None:
        payload = text.encode()
        header = bytearray([0x81])
        mask = os.urandom(4)
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", length)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", length)
        header += mask
        header += bytes(byte ^ mask[index % 4] for index, byte in enumerate(payload))
        self.socket.sendall(bytes(header))

    def receive(self) -> str:
        while True:
            first, second = self._read(2)
            opcode = first & 0x0F
            length = second & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if second & 0x80 else b""
            data = self._read(length)
            if mask:
                data = bytes(byte ^ mask[index % 4] for index, byte in enumerate(data))
            if opcode == 0x9:      # ping
                continue
            if opcode == 0x8:      # close
                raise EOFError("the browser closed the connection")
            if opcode in (0x0, 0x1, 0x2):
                return data.decode("utf-8", "replace")

    def close(self) -> None:
        try:
            self.socket.close()
        except OSError:
            pass


class DevTools:
    """Minimal client for the Chrome DevTools Protocol."""

    def __init__(self, url: str):
        self.websocket = WebSocket(url)
        self.counter = 0

    def call(self, method: str, **params):
        self.counter += 1
        message_id = self.counter
        self.websocket.send(json.dumps({"id": message_id, "method": method, "params": params}))
        while True:
            message = json.loads(self.websocket.receive())
            if message.get("id") == message_id:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message.get("result", {})
    def evaluate(self, expression: str):
        result = self.call(
            "Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True
        )
        if result.get("exceptionDetails"):
            raise RuntimeError(result["exceptionDetails"])
        return result.get("result", {}).get("value")

    def key(self, name: str, code: int) -> None:
        for event_type in ("keyDown", "keyUp"):
            self.call(
                "Input.dispatchKeyEvent",
                type=event_type,
                key=name,
                code=name,
                windowsVirtualKeyCode=code,
                nativeVirtualKeyCode=code,
            )

    def close(self) -> None:
        self.websocket.close()


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def find_browser() -> str | None:
    for name in BROWSERS:
        path = shutil.which(name)
        if path:
            return path
    return None


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # noqa: D102 - silence the server
        pass


def serve(directory: str) -> tuple[http.server.ThreadingHTTPServer, str]:
    port = free_port()
    handler = functools.partial(QuietHandler, directory=directory)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def open_tab(port: int, url: str) -> DevTools:
    """Opens a new browser tab and connects to it.

    Every page is checked in its own tab, so that the focus state of the
    browser cannot influence the result.
    """
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/json/new?{urllib.parse.quote(url, safe=':/?=&')}",
        method="PUT",
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        target = json.load(response)
    return DevTools(target["webSocketDebuggerUrl"])


def close_tab(port: int, target_id: str) -> None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/close/{target_id}", timeout=5):
            pass
    except (urllib.error.URLError, OSError):
        pass


def build_example_site() -> str:
    hugo = shutil.which("hugo")
    if not hugo:
        sys.exit("error: hugo is not installed – cannot build the example site")
    destination = tempfile.mkdtemp(prefix="plural-keyboard-")
    result = subprocess.run(
        [hugo, "--source", EXAMPLE_SITE, "--minify", "--destination", destination],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        sys.exit(f"error: the example site did not build (exit code {result.returncode})")
    return destination


# Expressions that run inside the browser.
FOCUS_INFO = """
(() => {
    const el = document.activeElement;
    if (!el || el === document.body || el === document.documentElement) {
        return {state: 'outside'};
    }
    const style = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return {
        state: 'element',
        tag: el.tagName.toLowerCase(),
        cls: el.className || '',
        label: (el.textContent || '').trim().slice(0, 40),
        href: el.getAttribute('href') || '',
        outlineStyle: style.outlineStyle,
        outlineWidth: parseFloat(style.outlineWidth) || 0,
        outlineColor: style.outlineColor,
        offset: parseFloat(style.outlineOffset) || 0,
        clipped: style.clipPath !== 'none' || style.clip !== 'auto',
        width: Math.round(rect.width),
        height: Math.round(rect.height),
        visible: style.visibility === 'visible' && style.display !== 'none',
        order: [...document.querySelectorAll('a[href],button,input,select,textarea')]
            .filter(node => node.tabIndex >= 0)
            .indexOf(el),
    };
})()
"""

DOM_ORDER = """
[...document.querySelectorAll('a[href],button,input,select,textarea')]
    .filter(node => node.tabIndex >= 0)
    .map(node => {
        const style = getComputedStyle(node);
        const rect = node.getBoundingClientRect();
        return {
            tag: node.tagName.toLowerCase(),
            href: node.getAttribute('href') || '',
            label: (node.textContent || '').trim().slice(0, 40),
            visible: style.visibility === 'visible' && style.display !== 'none'
                && rect.width > 0 && rect.height > 0,
        };
    })
"""


def luminance(colour: tuple[int, int, int]) -> float:
    channels = []
    for channel in colour:
        value = channel / 255
        channels.append(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: tuple[int, int, int], second: tuple[int, int, int]) -> float:
    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def parse_rgb(colour: str) -> tuple[int, int, int]:
    """Turns "rgb(0, 95, 204)" into (0, 95, 204)."""
    numbers = colour[colour.find("(") + 1: colour.rfind(")")].split(",")[:3]
    return tuple(int(float(number)) for number in numbers)  # type: ignore[return-value]


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------
class Result:
    def __init__(self):
        self.errors: list[str] = []
        self.checks = 0

    def check(self, condition: bool, message: str) -> bool:
        self.checks += 1
        if not condition:
            self.errors.append(message)
        return condition


def check_page(devtools: DevTools, url: str, label: str, result: Result) -> None:
    devtools.call("Page.navigate", url=url)
    for _ in range(50):
        if devtools.evaluate("document.readyState") == "complete":
            break
        time.sleep(0.1)
    time.sleep(0.2)

    prefix = f"{label} ({url})"

    # 1. The first key press reaches the skip link.
    devtools.key("Tab", 9)
    info = devtools.evaluate(FOCUS_INFO)
    if not result.check(info.get("state") == "element", f"{prefix}: the first Tab does not focus an element"):
        return
    result.check(
        "skip-link" in info.get("cls", ""),
        f"{prefix}: the first Tab focuses “{info.get('cls')}” instead of the skip link",
    )
    result.check(
        not info.get("clipped", True) and info.get("width", 0) > 10 and info.get("height", 0) > 10,
        f"{prefix}: the skip link stays invisible while it is focused",
    )
    result.check(
        info.get("outlineStyle") not in (None, "none") and info.get("outlineWidth", 0) >= 2,
        f"{prefix}: the skip link has no visible focus indicator",
    )

    # 2. The skip link moves the focus to the main landmark.
    devtools.key("Enter", 13)
    time.sleep(0.2)
    info = devtools.evaluate(FOCUS_INFO)
    result.check(
        info.get("tag") == "main",
        f"{prefix}: the skip link does not move the focus to the main landmark",
    )
    result.check(
        devtools.evaluate("location.hash") == "#main-content",
        f"{prefix}: the skip link does not set the fragment to #main-content",
    )

    # 3. The focus order follows the document and every element is visible.
    # The page is loaded again, so that the focus starts at the top of the
    # document and not behind the main landmark of the skip link.
    devtools.call("Page.navigate", url="about:blank")
    time.sleep(0.1)
    devtools.call("Page.navigate", url=url)
    for _ in range(50):
        if devtools.evaluate("document.readyState") == "complete":
            break
        time.sleep(0.1)
    time.sleep(0.2)
    dom_order = devtools.evaluate(DOM_ORDER)
    expected = [item for item in dom_order if item["visible"]]
    visited = []
    left_document = False
    for _ in range(len(dom_order) + 2):
        devtools.key("Tab", 9)
        info = devtools.evaluate(FOCUS_INFO)
        if info.get("state") == "outside":
            # The focus left the document – the browser takes over.
            left_document = True
            break
        if info.get("tag") == "main":
            continue
        if visited and info.get("order") == visited[0].get("order"):
            # The focus wrapped around to the first element.
            break
        visited.append(info)
        result.check(
            info.get("outlineStyle") not in (None, "none") and info.get("outlineWidth", 0) >= 2,
            f"{prefix}: “{info.get('label')}” has no visible focus indicator",
        )
        result.check(
            info.get("visible", False) and info.get("width", 0) > 0,
            f"{prefix}: “{info.get('label')}” is focused but not visible",
        )

    reached = [item.get("order", -1) for item in visited]
    result.check(
        reached == sorted(reached),
        f"{prefix}: the focus order does not follow the order of the document",
    )
    result.check(
        len(visited) == len(expected),
        f"{prefix}: not every focusable element can be reached with the keyboard "
        f"({len(visited)} of {len(expected)} reached)",
    )

    # 4. No keyboard trap: the focus can leave the last element of the page.
    result.check(
        left_document or (bool(reached) and reached[-1] == len(dom_order) - 1),
        f"{prefix}: the focus never leaves the page – possible keyboard trap",
    )


def check_contrast(devtools: DevTools, url: str, result: Result) -> None:
    devtools.call("Page.navigate", url=url)
    for _ in range(50):
        if devtools.evaluate("document.readyState") == "complete":
            break
        time.sleep(0.1)
    time.sleep(0.2)

    for scheme in SCHEMES:
        devtools.evaluate(
            "document.documentElement.setAttribute('data-scheme', '%s')" % scheme
        )
        time.sleep(0.1)
        devtools.key("Tab", 9)
        info = devtools.evaluate(FOCUS_INFO)
        background = parse_rgb(devtools.evaluate("getComputedStyle(document.body).backgroundColor"))
        ring = parse_rgb(info.get("outlineColor", "rgb(0, 0, 0)"))
        ratio = contrast(ring, background)
        result.check(
            ratio >= 3.0,
            f"focus ring in the {scheme} scheme has only {ratio:.2f}:1 contrast to the page background",
        )


def main(argv: list[str]) -> int:
    browser = find_browser()
    if not browser:
        print("skipped: no Chromium or Chrome binary found – the keyboard checks need a browser")
        return 0

    if len(argv) > 1:
        build_dir = argv[1]
        if not os.path.isdir(build_dir):
            sys.exit(f"error: {build_dir} is not a directory")
        temporary = None
    else:
        temporary = build_example_site()
        build_dir = temporary

    server, base_url = serve(build_dir)
    port = free_port()
    process = subprocess.Popen(
        [
            browser,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            "--window-size=1280,900",
            f"--remote-debugging-port={port}",
            "--remote-allow-origins=*",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    devtools = None
    try:
        target = None
        for _ in range(60):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as response:
                    targets = json.load(response)
                pages = [item for item in targets if item.get("type") == "page"]
                if pages:
                    target = pages[0]
                    break
            except (urllib.error.URLError, OSError, json.JSONDecodeError):
                pass
            time.sleep(0.25)
        if target is None:
            sys.exit("error: the browser did not start")

        result = Result()
        for label, path in PAGES:
            # Every page is checked in its own tab, so that the focus state of
            # the browser cannot influence the result.
            devtools = open_tab(port, base_url + path)
            devtools.call("Page.enable")
            devtools.call("Runtime.enable")
            # The headless browser has no window focus – this emulation makes
            # the :focus pseudo class work, so that the skip link can be
            # checked.
            devtools.call("Emulation.setFocusEmulationEnabled", enabled=True)
            try:
                check_page(devtools, base_url + path, label, result)
            finally:
                devtools.close()
                devtools = None

        devtools = open_tab(port, base_url + "/")
        devtools.call("Page.enable")
        devtools.call("Runtime.enable")
        devtools.call("Emulation.setFocusEmulationEnabled", enabled=True)
        try:
            check_contrast(devtools, base_url + "/", result)
        finally:
            devtools.close()
            devtools = None

        print(f"browser: {browser}")
        print(f"pages:   {len(PAGES)}")
        print(f"checks:  {result.checks}")
        for message in result.errors:
            print(f"  ERROR {message}")
        print()
        if result.errors:
            print(f"result: FAILED ({len(result.errors)} error(s))")
            return 1
        print("result: OK")
        return 0
    finally:
        if devtools is not None:
            devtools.close()
        try:
            process.kill()
            process.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            pass
        server.shutdown()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
