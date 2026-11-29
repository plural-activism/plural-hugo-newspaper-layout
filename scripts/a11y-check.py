#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Static accessibility checks for the rendered example site.

The script inspects the HTML that Hugo produces and verifies the structural
rules of the WCAG 2.1 AA baseline that can be checked without a browser:

* exactly one ``main`` landmark with the id ``main-content``
* a skip link that is the first focusable element and points at that landmark
* no JavaScript at all (the theme works without it)
* a language on the ``html`` element
* alternative text on every image
* a logical heading order with exactly one ``h1``
* unique ids and resolvable ARIA references
* no redundant roles, no ``aria-label`` that repeats the visible text
* a hint on every link that opens a new tab

Usage::

    python3 scripts/a11y-check.py [BUILD_DIR]

Without an argument the example site is built into a temporary directory with
Hugo. The script only needs Python 3 – there is no third party dependency.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE_SITE = os.path.join(REPO_ROOT, "exampleSite")

# Elements that are focusable by default.
FOCUSABLE = {"a", "button", "input", "select", "textarea"}
# Roles that are implied by the element itself.
IMPLIED_ROLES = {
    "nav": "navigation",
    "main": "main",
    "header": "banner",
    "footer": "contentinfo",
    "aside": "complementary",
    "article": "article",
    "section": "region",
    "form": "form",
    "button": "button",
    "img": "img",
    "ul": "list",
    "ol": "list",
    "li": "listitem",
}
LANDMARK_ROLES = {"banner", "contentinfo", "main", "navigation", "complementary", "search", "form"}


class Node:
    """A very small DOM node – enough for the checks below."""

    __slots__ = ("tag", "attrs", "children", "parent", "text", "index")

    def __init__(self, tag: str, attrs: dict, parent: "Node | None", index: int):
        self.tag = tag
        self.attrs = attrs
        self.children: list[Node] = []
        self.parent = parent
        self.text = ""
        self.index = index

    def own_text(self) -> str:
        """Text of the node itself, without the text of nested elements."""
        return " ".join(self.text.split())

    def descendant_text(self) -> str:
        parts = [self.text]
        for child in self.children:
            parts.append(child.descendant_text())
        return " ".join(" ".join(parts).split())

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


class TreeBuilder(HTMLParser):
    """Builds a small tree from the HTML source."""

    VOID = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document", {}, None, 0)
        self.stack = [self.root]
        self.counter = 0
        self.void_nodes: list[Node] = []

    def handle_starttag(self, tag, attrs):
        self.counter += 1
        node = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.stack[-1], self.counter)
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)
        else:
            self.void_nodes.append(node)

    def handle_startendtag(self, tag, attrs):
        self.counter += 1
        node = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.stack[-1], self.counter)
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].text += data


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str):
        self.errors.append(message)

    def warn(self, message: str):
        self.warnings.append(message)


def accessible_name(node: Node, ids: dict[str, Node]) -> str:
    """Approximation of the accessible name (enough for the checks below)."""
    label = node.attrs.get("aria-label")
    if label:
        return " ".join(label.split())
    labelledby = node.attrs.get("aria-labelledby")
    if labelledby:
        parts = []
        for ref in labelledby.split():
            target = ids.get(ref)
            if target is not None:
                parts.append(target.descendant_text())
        return " ".join(" ".join(parts).split())
    if node.tag in ("a", "button"):
        return node.descendant_text()
    return ""


def is_focusable(node: Node) -> bool:
    if node.tag == "a":
        return "href" in node.attrs
    if node.tag in ("button", "select", "textarea"):
        return True
    if node.tag == "input":
        return node.attrs.get("type", "").lower() not in ("hidden",)
    return False


def check_page(path: str, rel: str) -> Report:
    report = Report()
    with open(path, encoding="utf-8") as handle:
        source = handle.read()

    # Hugo's alias pages are meta refresh stubs without any content.
    if re.search(r"http-equiv=[\"']?refresh", source, re.I):
        return report

    builder = TreeBuilder()
    builder.feed(source)
    root = builder.root

    nodes = list(root.walk())
    by_tag: dict[str, list[Node]] = {}
    for node in nodes:
        by_tag.setdefault(node.tag, []).append(node)

    ids: dict[str, Node] = {}
    for node in nodes:
        node_id = node.attrs.get("id")
        if node_id:
            if node_id in ids:
                report.error(f'duplicate id "{node_id}"')
            else:
                ids[node_id] = node

    # -- document language ---------------------------------------------------
    html_nodes = by_tag.get("html", [])
    if not html_nodes:
        report.error("no <html> element")
    elif not html_nodes[0].attrs.get("lang"):
        report.error("the <html> element has no lang attribute")

    # -- viewport ------------------------------------------------------------
    for meta in by_tag.get("meta", []):
        if meta.attrs.get("name", "").lower() == "viewport":
            content = meta.attrs.get("content", "")
            if re.search(r"user-scalable=no", content, re.I):
                report.error("the viewport blocks zooming (user-scalable=no)")
            if re.search(r"maximum-scale\s*=\s*1(?![.0-9])", content, re.I):
                report.error("the viewport blocks zooming (maximum-scale=1)")

    # -- JavaScript ----------------------------------------------------------
    scripts = by_tag.get("script", [])
    if scripts:
        report.error(f"{len(scripts)} <script> element(s) – the theme must work without JavaScript")

    # -- landmarks -----------------------------------------------------------
    mains = by_tag.get("main", [])
    if len(mains) != 1:
        report.error(f"{len(mains)} <main> elements – exactly one is required")
    else:
        if mains[0].attrs.get("id") != "main-content":
            report.error('the <main> element has the id "%s" instead of "main-content"' % mains[0].attrs.get("id", ""))
        if mains[0].attrs.get("tabindex") != "-1":
            report.error('the <main> element needs tabindex="-1" to receive the focus of the skip link')

    for tag, role in (("header", "banner"), ("footer", "contentinfo")):
        # Only the top level header/footer are landmarks.
        top_level = [n for n in by_tag.get(tag, []) if n.parent is not root or n.parent.tag == "body"]
        for node in top_level:
            if node.attrs.get("role") == role:
                report.error(f"a top level <{tag}> carries the redundant role=\"{role}\"")

    for node in nodes:
        role = node.attrs.get("role")
        if role and node.tag in IMPLIED_ROLES and role == IMPLIED_ROLES[node.tag]:
            report.error(f'redundant role="{role}" on <{node.tag}>')

    # -- skip link -----------------------------------------------------------
    skip_links = [n for n in by_tag.get("a", []) if "skip-link" in n.attrs.get("class", "").split()]
    if len(skip_links) != 1:
        report.error(f"{len(skip_links)} skip links – exactly one is required")
    else:
        skip = skip_links[0]
        href = skip.attrs.get("href", "")
        if href != "#main-content":
            report.error(f'the skip link points to "{href}" instead of "#main-content"')
        if href.lstrip("#") not in ids:
            report.error("the skip link target does not exist")
        focusables = [n for n in nodes if is_focusable(n)]
        if focusables and focusables[0] is not skip:
            report.error("the skip link is not the first focusable element of the page")

    # -- headings ------------------------------------------------------------
    headings = [n for n in nodes if re.fullmatch(r"h[1-6]", n.tag)]
    if not headings:
        report.error("the page has no heading")
    else:
        h1 = [h for h in headings if h.tag == "h1"]
        if len(h1) != 1:
            report.error(f"{len(h1)} <h1> elements – exactly one is required")
        previous = 0
        for heading in headings:
            level = int(heading.tag[1])
            if previous and level > previous + 1:
                report.error(f"the heading order jumps from h{previous} to h{level} (“{heading.own_text()}”)")
            previous = level

    # -- images --------------------------------------------------------------
    for image in by_tag.get("img", []):
        if "alt" not in image.attrs:
            report.error(f'an <img> without alt attribute (src="{image.attrs.get("src", "")}")')

    # -- ARIA ----------------------------------------------------------------
    for node in nodes:
        for attribute in ("aria-labelledby", "aria-describedby", "aria-controls", "aria-owns"):
            value = node.attrs.get(attribute)
            if not value:
                continue
            for ref in value.split():
                if ref not in ids:
                    report.error(f'<{node.tag}> references the unknown id "{ref}" ({attribute})')
        label = node.attrs.get("aria-label")
        if label is not None:
            text = node.own_text()
            if text and " ".join(label.split()).lower() == text.lower():
                report.error(f'<{node.tag}> repeats its visible text in aria-label ("{label}")')
        role = node.attrs.get("role")
        if role in ("presentation", "none") and node.attrs.get("aria-label"):
            report.error(f'<{node.tag}> is hidden from assistive technology but has an aria-label')
        if node.tag == "a" and "hreflang" in node.attrs:
            report.error("hreflang is not valid on <a> elements (use <link> in the head)")

    # -- names of landmarks and widgets ---------------------------------------
    for node in nodes:
        role = node.attrs.get("role") or IMPLIED_ROLES.get(node.tag)
        if role in LANDMARK_ROLES and node.tag in ("nav", "aside", "section"):
            if not accessible_name(node, ids):
                report.error(f"<{node.tag}> is a landmark without an accessible name")

    # -- links that open a new tab -------------------------------------------
    for link in by_tag.get("a", []):
        if link.attrs.get("target") == "_blank":
            hint = link.descendant_text().lower()
            if "new tab" not in hint and "new window" not in hint:
                report.error(f'a link opens a new tab without a hint ("{link.own_text()}")')
        rel = link.attrs.get("rel", "")
        if "noopener" in rel and link.attrs.get("target") != "_blank":
            report.warn(f'rel="noopener" without target="_blank" ("{link.own_text()}")')

    # -- focus order ---------------------------------------------------------
    for node in nodes:
        tabindex = node.attrs.get("tabindex")
        if tabindex is not None and tabindex.lstrip("+").isdigit() and int(tabindex) > 0:
            report.error(f'<{node.tag}> has a positive tabindex="{tabindex}" – it breaks the focus order')

    # -- forms ---------------------------------------------------------------
    for field in by_tag.get("input", []) + by_tag.get("select", []) + by_tag.get("textarea", []):
        if field.attrs.get("type", "").lower() == "hidden":
            continue
        has_label = (
            field.attrs.get("aria-label")
            or field.attrs.get("aria-labelledby")
            or field.attrs.get("id") in ids
            and any(n.tag == "label" and n.attrs.get("for") == field.attrs.get("id") for n in nodes)
        )
        if not has_label:
            report.error(f"<{field.tag}> without a label")

    return report


def collect_pages(build_dir: str) -> list[tuple[str, str]]:
    pages = []
    for dirpath, _dirnames, filenames in os.walk(build_dir):
        for filename in sorted(filenames):
            if filename.endswith(".html"):
                full = os.path.join(dirpath, filename)
                pages.append((full, os.path.relpath(full, build_dir)))
    return sorted(pages, key=lambda item: item[1])


def build_example_site() -> str:
    hugo = shutil.which("hugo")
    if not hugo:
        sys.exit("error: hugo is not installed – cannot build the example site")
    destination = tempfile.mkdtemp(prefix="plural-a11y-")
    command = [hugo, "--source", EXAMPLE_SITE, "--minify", "--destination", destination]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        sys.exit(f"error: the example site did not build (exit code {result.returncode})")
    return destination


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        build_dir = argv[1]
        if not os.path.isdir(build_dir):
            sys.exit(f"error: {build_dir} is not a directory")
        temporary = None
    else:
        temporary = build_example_site()
        build_dir = temporary

    try:
        pages = collect_pages(build_dir)
        if not pages:
            sys.exit(f"error: no HTML pages found in {build_dir}")

        failures = 0
        warnings = 0
        for path, rel in pages:
            report = check_page(path, rel)
            if report.errors or report.warnings:
                print(f"{rel}")
                for message in report.errors:
                    print(f"  ERROR   {message}")
                    failures += 1
                for message in report.warnings:
                    print(f"  WARNING {message}")
                    warnings += 1

        print()
        print(f"checked {len(pages)} pages: {failures} error(s), {warnings} warning(s)")
        if failures:
            print("result: FAILED")
            return 1
        print("result: OK")
        return 0
    finally:
        if temporary:
            shutil.rmtree(temporary, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
