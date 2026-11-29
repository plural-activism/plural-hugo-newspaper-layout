#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Performance budget check for the example site.

The script measures the built example site and compares the result with the
budgets in ``scripts/perf-budget.json``. It is the automated part of the
performance methodology that is documented in ``PERFORMANCE.md``.

Measured metrics:

* JavaScript – the number of script files and of ``<script>`` elements
* CSS – the size of the stylesheet, raw and compressed
* Fonts – the number of external font requests
* Third party requests – resources that are loaded from another server
* Document weight – HTML + CSS + images of every page, raw and compressed
* HTML size – the largest page
* Images – alternative text, ``loading`` attribute, dimensions
* Response time – the median response time of the local server

Usage::

    python3 scripts/perf-check.py [BUILD_DIR]

Without an argument the example site is built into a temporary directory.
The script only needs Python 3 – there is no third party dependency.
"""

from __future__ import annotations

import gzip
import http.client
import http.server
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from html.parser import HTMLParser

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE_SITE = os.path.join(REPO_ROOT, "exampleSite")
BUDGET_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "perf-budget.json")

FONT_SUFFIXES = (".woff", ".woff2", ".ttf", ".otf", ".eot")
IMAGE_SUFFIXES = (".svg", ".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif")

# The response time is measured on the pages that cover the templates.
TIMING_PATHS = ["/", "/posts/", "/posts/community-kitchen/", "/tags/"]
TIMING_REQUESTS = 20
TIMING_WARMUP = 1


class ResourceParser(HTMLParser):
    """Collects the resources a browser would fetch for a page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stylesheets: list[str] = []
        self.scripts: list[str] = []
        self.image_urls: list[str] = []
        self.fonts: list[str] = []
        self.external: list[str] = []
        self.script_elements = 0

    def handle_starttag(self, tag, attrs):
        values = {key: (value or "") for key, value in attrs}

        def add(bucket, url):
            if not url:
                return
            bucket.append(url)
            if url.startswith(("http://", "https://", "//")):
                self.external.append(url)

        if tag == "script":
            self.script_elements += 1
            add(self.scripts, values.get("src"))
        elif tag == "link":
            rel = values.get("rel", "").lower()
            href = values.get("href")
            if rel == "stylesheet":
                add(self.stylesheets, href)
            elif rel == "preload" and values.get("as", "").lower() == "font":
                add(self.fonts, href)
            elif rel == "prefetch":
                add(self.fonts, href)
        elif tag == "img":
            add(self.image_urls, values.get("src"))
        elif tag in ("iframe", "frame", "embed", "object"):
            add(self.scripts, values.get("src") or values.get("data"))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)


class ImageParser(HTMLParser):
    """Collects the attributes of the images of a page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images: list[dict] = []

    def handle_starttag(self, tag, attrs):
        if tag != "img":
            return
        values = {key: (value if value is not None else "") for key, value in attrs}
        self.images.append(values)


def gzip_size(data: bytes) -> int:
    return len(gzip.compress(data, 9))


def is_external(url: str) -> bool:
    return url.startswith(("http://", "https://", "//"))


def collect_pages(build_dir: str) -> list[str]:
    pages = []
    for dirpath, _dirnames, filenames in os.walk(build_dir):
        for filename in sorted(filenames):
            if filename.endswith(".html"):
                pages.append(os.path.join(dirpath, filename))
    return sorted(pages)


def read_file(path: str) -> bytes:
    with open(path, "rb") as handle:
        return handle.read()


def measure(build_dir: str, budget: dict) -> list[tuple[str, str, str, bool, str]]:
    """Returns a list of (metric, measured, budget, ok, note)."""
    results: list[tuple[str, str, str, bool, str]] = []
    pages = collect_pages(build_dir)

    # -- JavaScript ---------------------------------------------------------
    script_files = []
    for dirpath, _dirnames, filenames in os.walk(build_dir):
        for filename in filenames:
            if filename.endswith(".js") or filename.endswith(".mjs"):
                script_files.append(os.path.join(dirpath, filename))
    script_elements = 0
    font_references: list[str] = []
    external: dict[str, set[str]] = {}

    page_weights = []
    html_sizes = []
    image_issues = {"without_loading": 0, "without_alt": 0, "without_dimensions": 0}
    images_total = 0
    images_eager = 0

    for page in pages:
        source = read_file(page)
        html = source.decode("utf-8", "replace")
        relative = os.path.relpath(page, build_dir)

        parser = ResourceParser()
        parser.feed(html)
        script_elements += parser.script_elements
        font_references.extend(parser.fonts)
        external[relative] = set(parser.external)

        image_parser = ImageParser()
        image_parser.feed(html)
        for image in image_parser.images:
            images_total += 1
            if "alt" not in image:
                image_issues["without_alt"] += 1
            loading = image.get("loading", "")
            if not loading:
                image_issues["without_loading"] += 1
            elif loading == "eager":
                images_eager += 1
            if not (image.get("width") and image.get("height")):
                image_issues["without_dimensions"] += 1

        # -- document weight ------------------------------------------------
        raw = len(source)
        compressed = gzip_size(source)
        for href in parser.stylesheets:
            path = os.path.join(build_dir, href.lstrip("/").split("?")[0])
            if os.path.exists(path):
                data = read_file(path)
                raw += len(data)
                compressed += gzip_size(data)
        for src in parser.image_urls:
            if not src or is_external(src):
                continue
            path = os.path.join(build_dir, src.lstrip("/").split("?")[0])
            if os.path.exists(path):
                data = read_file(path)
                raw += len(data)
                compressed += gzip_size(data)
        page_weights.append((relative, raw, compressed))
        html_sizes.append((relative, len(source)))

    # -- CSS ----------------------------------------------------------------
    css_files = []
    for dirpath, _dirnames, filenames in os.walk(build_dir):
        for filename in filenames:
            if filename.endswith(".css"):
                css_files.append(os.path.join(dirpath, filename))
    css_raw = sum(len(read_file(path)) for path in css_files)
    css_gzip = sum(gzip_size(read_file(path)) for path in css_files)

    # -- fonts --------------------------------------------------------------
    font_files = []
    for dirpath, _dirnames, filenames in os.walk(build_dir):
        for filename in filenames:
            if filename.lower().endswith(FONT_SUFFIXES):
                font_files.append(os.path.join(dirpath, filename))
    font_requests = len(font_files) + len(font_references)

    # -- third party --------------------------------------------------------
    third_party = sum(len(urls) for urls in external.values())
    third_party_urls = sorted({url for urls in external.values() for url in urls})

    # -- results ------------------------------------------------------------
    javascript_budget = budget["javascript"]["max_bytes"]
    javascript = sum(len(read_file(path)) for path in script_files)
    results.append((
        "JavaScript (bytes)",
        f"{javascript} B in {len(script_files)} file(s), {script_elements} <script> element(s)",
        f"max {javascript_budget} B",
        javascript <= javascript_budget and script_elements == 0,
        "the theme works without JavaScript",
    ))

    css_budget = budget["css"]["max_gzip_bytes"]
    results.append((
        "CSS (gzip)",
        f"{css_gzip} B gzip, {css_raw} B raw, {len(css_files)} file(s)",
        f"max {css_budget} B",
        css_gzip <= css_budget,
        "",
    ))

    font_budget = budget["fonts"]["max_external_requests"]
    results.append((
        "External font requests",
        str(font_requests),
        f"max {font_budget}",
        font_requests <= font_budget,
        "the theme uses a system font stack",
    ))

    third_party_budget = budget["third_party"]["max_requests_per_page"]
    results.append((
        "Third party requests",
        f"{third_party} in {len(pages)} pages",
        f"max {third_party_budget}",
        third_party <= third_party_budget,
        ", ".join(third_party_urls[:3]),
    ))

    heaviest = max(page_weights, key=lambda item: item[2])
    page_budget = budget["page"]["max_gzip_bytes"]
    results.append((
        "Document weight (gzip)",
        f"{heaviest[2]} B on {heaviest[0]}",
        f"max {page_budget} B",
        heaviest[2] <= page_budget,
        "",
    ))

    heaviest_raw = max(page_weights, key=lambda item: item[1])
    page_raw_budget = budget["page"]["max_raw_bytes"]
    results.append((
        "Document weight (raw)",
        f"{heaviest_raw[1]} B on {heaviest_raw[0]}",
        f"max {page_raw_budget} B",
        heaviest_raw[1] <= page_raw_budget,
        "",
    ))

    biggest_html = max(html_sizes, key=lambda item: item[1])
    html_budget = budget["html"]["max_raw_bytes"]
    results.append((
        "HTML (raw)",
        f"{biggest_html[1]} B on {biggest_html[0]}",
        f"max {html_budget} B",
        biggest_html[1] <= html_budget,
        "",
    ))

    loading_budget = budget["images"]["max_without_loading"]
    results.append((
        "Images without loading attribute",
        f"{image_issues['without_loading']} of {images_total} ({images_eager} eager)",
        f"max {loading_budget}",
        image_issues["without_loading"] <= loading_budget,
        "",
    ))

    alt_budget = budget["images"]["max_without_alt"]
    results.append((
        "Images without alt attribute",
        f"{image_issues['without_alt']} of {images_total}",
        f"max {alt_budget}",
        image_issues["without_alt"] <= alt_budget,
        "",
    ))

    return results


def serve(build_dir: str) -> tuple[http.server.ThreadingHTTPServer, int]:
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=build_dir, **kwargs)

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, server.server_address[1]


def measure_response_time(build_dir: str, budget: dict) -> list[tuple[str, str, str, bool, str]]:
    results = []
    server, port = serve(build_dir)
    try:
        for path in TIMING_PATHS:
            target = os.path.join(build_dir, path.lstrip("/"))
            if os.path.isdir(target):
                target = os.path.join(target, "index.html")
            if not os.path.exists(target):
                continue
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
            for _ in range(TIMING_WARMUP):
                connection.request("GET", path)
                connection.getresponse().read()
            samples = []
            for _ in range(TIMING_REQUESTS):
                start = time.perf_counter()
                connection.request("GET", path)
                response = connection.getresponse()
                response.read()
                samples.append((time.perf_counter() - start) * 1000)
            connection.close()
            median = statistics.median(samples)
            limit = budget["response_time"]["max_median_ms"]
            results.append((
                f"Response time {path}",
                f"{median:.2f} ms median ({min(samples):.2f}–{max(samples):.2f} ms)",
                f"max {limit} ms",
                median <= limit,
                f"{TIMING_REQUESTS} requests, warm cache",
            ))
    finally:
        server.shutdown()
    return results


def build_example_site() -> str:
    hugo = shutil.which("hugo")
    if not hugo:
        sys.exit("error: hugo is not installed – cannot build the example site")
    destination = tempfile.mkdtemp(prefix="plural-perf-")
    result = subprocess.run(
        [hugo, "--source", EXAMPLE_SITE, "--minify", "--destination", destination],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        sys.exit(f"error: the example site did not build (exit code {result.returncode})")
    return destination


def main(argv: list[str]) -> int:
    with open(BUDGET_FILE, encoding="utf-8") as handle:
        budget = json.load(handle)

    if len(argv) > 1:
        build_dir = argv[1]
        if not os.path.isdir(build_dir):
            sys.exit(f"error: {build_dir} is not a directory")
        temporary = None
    else:
        temporary = build_example_site()
        build_dir = temporary

    try:
        results = measure(build_dir, budget)
        results += measure_response_time(build_dir, budget)

        failures = 0
        print(f"performance budgets of {os.path.relpath(BUDGET_FILE, REPO_ROOT)}")
        print(f"build: {build_dir}\n")
        for metric, measured, limit, ok, note in results:
            status = "OK  " if ok else "FAIL"
            if not ok:
                failures += 1
            print(f"  [{status}] {metric:36s} {measured:>44s}  {limit}")
            if note:
                print(f"           {'':36s} {note}")
        print()
        if failures:
            print(f"result: FAILED ({failures} budget(s) exceeded)")
            return 1
        print("result: OK")
        return 0
    finally:
        if temporary:
            shutil.rmtree(temporary, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
