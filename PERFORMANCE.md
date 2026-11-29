<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Performance

This document defines how the performance of the theme is measured, which
budgets apply, and how they are enforced.

## 1. Principles

1. **Zero JavaScript.** The theme ships without JavaScript. Navigation,
   reading, taxonomy browsing and pagination work without scripting.
2. **One stylesheet, no build step.** `assets/css/main.css` is plain CSS,
   processed by Hugo Pipes. There is no bundler, no preprocessor and no
   JavaScript toolchain in the repository.
3. **No external requests.** Every resource – stylesheet, picture, icon – is
   served from the same site. No font is loaded from a third party.
4. **Small by default, checked automatically.** The budgets of section 4 are
   enforced by `scripts/perf-check.py` in continuous integration.

## 2. What is measured, and why

`PLANNING.md` (§5.1) asks for "local load times under 100 ms" and leaves
open which metric that is (TTFB, FCP, LCP) and in which environment. This
section closes that question.

| Metric | Enforced | Reason |
|---|---|---|
| **Bytes** (JavaScript, CSS, fonts, page weight) | yes | Deterministic and independent of the machine, the browser and the network. A regression is caught on every push. |
| **Response time of the local server** | yes | This is the interpretation of the "under 100 ms" requirement of `PLANNING.md` §5.1: the time the site needs to deliver a page from a local server. |
| First Contentful Paint / Largest Contentful Paint | no | They depend on the device, the browser and the network. Reproducible in CI only with a browser and a Lighthouse installation, which would introduce a JavaScript toolchain into a repository that deliberately has none. |
| Lighthouse score | no | Same reason. Lighthouse is documented as a manual measurement in section 6. |

The enforced budgets are therefore **hard numbers that a regression can
break**, and the paint metrics are **documented measurements that a person
runs before a release** (section 6).

## 3. Methodology

### 3.1 Prerequisites

- Hugo ≥ 0.158.0 (verified with 0.169.0, the version used in CI)
- Python 3.9 or newer (standard library only)
- Optional: Chromium or Chrome, only for the keyboard check of
  `scripts/keyboard-check.py`

### 3.2 Measuring the budgets

```bash
# Builds the example site into a temporary directory and checks the budgets.
python3 scripts/perf-check.py

# Checks an existing build.
python3 scripts/perf-check.py /tmp/build
```

The script

1. collects every file of the build,
2. parses every generated page and collects the resources a browser would
   fetch (stylesheet, images, scripts, preloads),
3. computes the size of the document (HTML + CSS + images) per page, raw and
   compressed with gzip level 9,
4. serves the build with a local HTTP server and measures the response time.

### 3.3 Measuring the response time

The response time is the time between sending the request and receiving the
complete response body. It is an upper bound of the time to first byte
(TTFB), because the body is read as well.

The procedure is fixed, so that two runs are comparable:

| Step | Value |
|---|---|
| Server | The built site, served by `http.server` from the build directory |
| Connection | One keep-alive connection per path (no connection setup in the measurement) |
| Warm-up | One request per path, not measured (the first request renders the page) |
| Samples | 20 requests per path |
| Statistic | The **median** of the samples; the minimum and the maximum are reported as well |
| Paths | `/`, `/posts/`, `/posts/community-kitchen/`, `/tags/` – one page per template |

The measurement runs against the *built* site, because that is what a visitor
receives. The Hugo development server (`hugo server`) renders the pages on
demand and is a few times slower; it is measured separately in section 6.

### 3.4 Reference environment

The recorded numbers of section 5 were measured on:

| | |
|---|---|
| CPU / RAM | x86_64, 8 vCPU |
| OS | Linux 6.x |
| Python | 3.12 |
| Hugo | 0.169.0 (extended not required) |
| Server | `http.server` from the Python standard library, local loopback |

The budgets are regression guards, not a promise about the hardware of a
visitor. The response time budget has a factor of more than 100 between the
measured value and the limit, so that a slower CI runner does not fail the
build.

## 4. Budgets

The budgets live in `scripts/perf-budget.json` and are read by
`scripts/perf-check.py`. They follow `PLANNING.md` §5.2.

| Metric | Budget | Source | Measured |
|---|---|---|---|
| JavaScript per site | **0 B**, no `<script>` element | `PLANNING.md` §5.2 | 0 B, 0 elements |
| CSS bundle (gzip) | **< 30 KB** | `PLANNING.md` §5.2 | 3.3 KB |
| External font requests | **0** | `PLANNING.md` §5.2 | 0 |
| Third party requests per page | **0** | principle 3 | 0 |
| Document weight (gzip) | **< 20 KB** | initial budget | 7.6 KB (front page) |
| Document weight (raw) | **< 50 KB** | initial budget | 35.2 KB (front page) |
| HTML of the largest page (raw) | **< 20 KB** | initial budget | 12.9 KB (front page) |
| Images without `loading` attribute | **0** | initial budget | 0 of 10 |
| Images without `alt` attribute | **0** | `ACCESSIBILITY.md` | 0 of 10 |
| Response time, median | **< 100 ms** | `PLANNING.md` §5.1 | 0.43–0.52 ms |

The budgets for the page weight are about 2.7 times the measured value. That
is enough room for more content, but small enough to catch a change that
brings in a font file, a JavaScript library or unoptimised pictures.

## 5. Result of the last run

```bash
$ python3 scripts/perf-check.py
performance budgets of scripts/perf-budget.json

  [OK  ] JavaScript (bytes)                        0 B in 0 file(s), 0 <script> element(s)  max 0 B
  [OK  ] CSS (gzip)                                    3341 B gzip, 19153 B raw, 1 file(s)  max 30720 B
  [OK  ] External font requests                                                          0  max 0
  [OK  ] Third party requests                                                0 in 53 pages  max 0
  [OK  ] Document weight (gzip)                                       7571 B on index.html  max 20480 B
  [OK  ] Document weight (raw)                                       35195 B on index.html  max 51200 B
  [OK  ] HTML (raw)                                                  12898 B on index.html  max 20480 B
  [OK  ] Images without loading attribute                                0 of 10 (6 eager)  max 0
  [OK  ] Images without alt attribute                                              0 of 10  max 0
  [OK  ] Response time /                                     0.52 ms median (0.48–0.71 ms)  max 100 ms
  [OK  ] Response time /posts/                               0.50 ms median (0.42–1.04 ms)  max 100 ms
  [OK  ] Response time /posts/community-kitchen/                0.47 ms median (0.38–0.59 ms)  max 100 ms
  [OK  ] Response time /tags/                                0.43 ms median (0.38–0.54 ms)  max 100 ms

result: OK
```

Recorded on 2026-11-29 with the reference environment of section 3.4.

## 6. Manual measurements

The following measurements are not part of the automated budget, because they
need a browser or a network. They are run by hand before a release.

### 6.1 Development server

```bash
hugo server --source exampleSite --port 1313
```

The development server renders the pages on demand. Its response time is a
few times higher than the response time of the built site and is not a
budget – it only shows whether the templates are slow.

### 6.2 Lighthouse

Lighthouse needs Node.js, which the repository deliberately does not use. It
is therefore a manual tool, not a part of the continuous integration:

```bash
# 1. Build and serve the site
hugo --source exampleSite --minify --destination /tmp/build
(cd /tmp/build && python3 -m http.server 8080)

# 2. Measure in another terminal
npx lighthouse http://127.0.0.1:8080/ \
  --only-categories=performance,accessibility,best-practices,seo \
  --output=html --output-path=/tmp/lighthouse.html --chrome-flags="--headless"
```

What to look at:

| Metric | Expected value | Why |
|---|---|---|
| First Contentful Paint | < 1 s (local) | The page consists of one HTML file and one stylesheet. |
| Largest Contentful Paint | the lead picture of the front page | It is loaded with `loading="eager"` and `fetchpriority="high"`. |
| Total Blocking Time | 0 ms | There is no JavaScript. |
| Cumulative Layout Shift | 0 | The pictures have a fixed aspect ratio, the theme sets `font-size` in `rem`. |
| Speed Index | – | Depends on the device. |

### 6.3 WebPageTest

WebPageTest measures a real network and a real browser and is useful to see
the behaviour under a slow connection. It cannot be part of a pull request
check (it needs a public URL and takes minutes), so it is scheduled
separately.

## 7. JavaScript policy

**The default is zero JavaScript, and the theme keeps it at zero.**

The budget `javascript.max_bytes = 0` in `scripts/perf-budget.json` fails the
build as soon as a script file or a `<script>` element appears. The check
also covers the site configuration: a theme user who adds a script in their
own template breaks the budget of the example site only if the script ends up
in the built site.

Why zero:

- The theme has no interactive component that needs scripting. The navigation,
  the pagination, the widgets and the colour schemes work with HTML and CSS.
- A script costs bytes on every page, delays the first paint and can break
  the page for readers who cannot run it.
- Without scripting there is no keyboard trap, no focus management to keep in
  sync and no additional accessibility risk.

If a future feature needs a script, it has to be justified in this document
and it has to follow these rules:

1. The page works completely without the script (progressive enhancement).
2. The script is loaded with `defer` and is below **5 KB gzip**
   (`PLANNING.md` §5.2).
3. The script only enhances an existing HTML structure; it does not create
   content that is missing without it.
4. The budget in `scripts/perf-budget.json` is raised explicitly, with a
   comment that names the feature.

No such script exists today.

## 8. Known limitations

1. **The paint metrics are not enforced.** They need a browser and a
   Lighthouse installation. The budget of section 4 catches weight
   regressions, not paint regressions.
2. **The response time is measured on the loopback interface.** It says
   something about the templates and the build, not about the hosting or the
   network of a visitor.
3. **The pictures of the example site are SVG illustrations.** Real
   photographs would be much heavier. The theme sets `loading="lazy"` for
   the pictures below the fold and reserves their space with an aspect ratio,
   but it does not create responsive `srcset` variants yet (see below).
4. **The compression level is fixed.** The budgets use gzip level 9, a server
   may compress less strongly. The real transfer size is therefore slightly
   larger than the measured value.
5. **The caching headers are the job of the hosting.** The theme cannot set
   `Cache-Control` for the fingerprinted CSS file; that belongs to the
   deployment.

## 9. Follow-ups

- **Responsive pictures.** `layouts/partials/post/image.html` resolves page
  resources, site assets and plain URLs. Raster pictures could be delivered
  in several widths with `srcset` and `sizes`, which Hugo can generate during
  the build. This is the biggest remaining lever for a site with
  photographs.
- **Preload of the stylesheet.** A `<link rel="preload" as="style">` for the
  fingerprinted CSS file could remove a round trip. It has to be measured
  first, because the stylesheet is already in the head of the document.
- **Budget for the number of requests.** The budget file counts bytes; a
  budget for the number of requests per page would catch a page that loads
  many small files.

## 10. Changing a budget

1. Change the value in `scripts/perf-budget.json` and add a comment that
   names the reason.
2. Run `python3 scripts/perf-check.py` and record the new measured value in
   section 4 of this document.
3. Let the continuous integration run pass.
4. If the budget is raised, describe in the pull request why the old value
   was not enough – a budget that is raised without a reason is not a
   budget.
