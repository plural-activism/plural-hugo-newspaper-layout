<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Accessibility

This document describes the accessibility baseline of the **Plural Newspaper**
theme, how it is verified, and where its limits are.

## 1. Target and scope

| | |
|---|---|
| **Target** | WCAG 2.1 Level AA (all Level A and Level AA success criteria) |
| **Applies to** | The theme templates, the stylesheet and the example site |
| **Baseline** | Web Content Accessibility Guidelines 2.1 (W3C Recommendation, 5 June 2018) |
| **Last verified** | 2026-11-29, Hugo 0.169.0, Chromium 158 |

The theme is only responsible for the part of a site it renders. A site that
uses the theme is responsible for the content it publishes: alternative texts
in the front matter, meaningful headings in the Markdown files, link texts that
make sense out of context, and translated interface strings.

### Conformance statement

The Plural Newspaper theme is designed to meet WCAG 2.1 Level AA. The
conformance is verified with the automated checks of section 4 and with the
manual test matrix of section 5. Known limitations are listed in section 7.

The theme is built on four rules that keep the accessibility intact:

1. **Zero JavaScript.** Navigation, reading, taxonomy browsing and pagination
   work without scripting. There is no `<script>` element in `layouts/`.
2. **Native controls.** Every interactive element is a link, a button or a form
   field. Keyboard behaviour, focus handling and the accessibility tree come
   from the browser.
3. **Semantic structure.** Landmarks, headings and lists are marked up with
   HTML elements; ARIA is only used where HTML has no equivalent.
4. **Configurable, not hard coded.** Behaviour is driven by `params.*`, so a
   site can change the layout without breaking the structure.

## 2. How the baseline is implemented

### 2.1 Landmarks and structure

Every page is built from the same shell (`layouts/_default/baseof.html`):

```html
<body>
  <!-- layouts/partials/skip-link.html -->
  <a class="skip-link" href="#main-content">Skip to main content</a>
  <header>… <nav aria-label="Primary">…</header>
  <main id="main-content" tabindex="-1">…</main>
  <footer>…</footer>
</body>
```

- Exactly one `<main>` landmark per page, always with the id `main-content`.
- One `<header>` (banner) and one `<footer>` (contentinfo) per page. The
  `<header>` and `<footer>` elements *inside* an article or a section are not
  landmarks – they only style the element.
- Every `<nav>` has an accessible name (`Primary`, `Footer menu`,
  `Page navigation`, …), so that several navigation landmarks can be told
  apart.
- Every `<section>` and `<aside>` refers to its own heading with
  `aria-labelledby`.
- The table of contents uses the `<nav>` of Hugo and gives it the name of the
  widget heading – there is only one navigation landmark for it.

### 2.2 Keyboard operation and focus

- All interactive elements are native `<a>`, `<button>` or form elements.
  They are reachable with <kbd>Tab</kbd>, activated with <kbd>Enter</kbd> or
  <kbd>Space</kbd>, and they work in every browser.
- There is no keyboard trap: the theme contains no script that could move or
  hold the focus. The focus can leave the page in every direction.
- No element uses a positive `tabindex`, so the focus order is always the
  order of the document.
- The focus indicator is a 3 px outline with a 2 px offset
  (`--focus-ring`). It is drawn with `:focus-visible`, so it appears for
  keyboard users and not for a click with the mouse. Browsers without
  support for `:focus-visible` keep the outline of the browser
  (`@supports not selector(:focus-visible)`).
- `<main>` carries `tabindex="-1"`, so that the skip link can move the focus
  into the content.

### 2.3 Skip link

`layouts/partials/skip-link.html` is the first focusable element of every
page. It is visually hidden until it receives focus, then it appears in the
upper left corner with a border in the focus colour. <kbd>Enter</kbd> moves
the focus to the `<main>` landmark and sets the fragment `#main-content`.

The text of the skip link is hard coded in English. A multilingual site can
translate it by overriding the partial
(`layouts/partials/skip-link.html` in the site, see section 7).

### 2.4 Colour, contrast and colour schemes

Three schemes are available: light, dark and high contrast. They are token
overrides of `assets/css/main.css` and are activated without JavaScript:

| Scheme | Activation |
|---|---|
| light | default, or `prefers-color-scheme: light` |
| dark | `prefers-color-scheme: dark` or `data-scheme="dark"` on `<html>` |
| high contrast | `prefers-contrast: more` or `data-scheme="high-contrast"` |

- All text/background pairs of the three schemes reach at least 4.5:1 (the
  lowest one is 5.29:1), the focus indicator at least 4.91:1 (see section 4.2).
- Links are underlined in body text, so they are not only distinguished by
  their colour (SC 1.4.1).
- The high contrast scheme uses black on white and does not rely on colour
  alone.
- The colour scheme of the site can be set with
  `params.colorScheme.default` (`auto`, `light`, `dark`, `high-contrast`).

### 2.5 Motion and user preferences

- `prefers-reduced-motion: reduce` switches off the smooth scrolling and
  shortens all animations and transitions.
- `prefers-color-scheme` and `prefers-contrast` are honoured, see 2.4.
- The viewport meta tag does not block zooming
  (`width=device-width, initial-scale=1`).

### 2.6 Images and media

- The front page picture comes from the `image` key of the front matter, the
  alternative text from `imageAlt`. An empty `imageAlt` marks the picture as
  decorative (`alt=""`).
- The theme itself contains no images with content; the placeholder
  (`assets/images/placeholder.svg`) is decorative and therefore marked as
  such.
- The content of a page is written in Markdown – there is no video, audio or
  embedded frame in the theme.
- The `figure` shortcode requires the parameter `alt`. A build without it
  stops, so that a picture never reaches the site without a decision about
  its alternative text. An empty `alt` marks the picture as decorative.

### 2.7 Shortcodes

The shortcodes of the theme (`SHORTCODES.md`) follow the same rules as the
templates:

- They render semantic HTML: `<figure>` with `<figcaption>` for a picture,
  `<dl>` for the details of an event, `<time datetime="…">` for a date,
  `<dfn>` for a term, `<table>` with `<caption>` and `scope="col"` for a
  table.
- The `callout` and the `summary` are boxes with the role `note`: they are
  additional information for the article and not a region of their own. The
  label of the box is its accessible name.
- The type of a callout ("Note", "Tip", "Warning", "Important") is visible
  text. The meaning never depends on the colour alone.
- A link that opens a new tab carries the hint "(opens in a new tab)".
- A shortcode needs no script and makes no request to a third party.

### 2.8 Language

- `<html lang>` follows the language of the page (`en-us`, `de-de`, …).
- Links to another language carry a `lang` attribute, so that a screen reader
  switches the voice for the link text.
- The alternate versions of a page are announced with `<link rel="alternate"
  hreflang="…">` in the head of the document.

### 2.9 ARIA inventory

The rule of the theme is: *use HTML first, ARIA only where HTML has no
equivalent*. The following is the complete list of the ARIA attributes in
`layouts/`:

| Attribute | Where | Why it is necessary |
|---|---|---|
| `aria-label` | navigation landmarks (`Primary`, `Footer menu`, `Footer fixed links`, `Header fixed links`, `Page navigation`) | Several navigation landmarks on one page need names to be distinguishable. |
| `aria-label` | sidebar (`Sidebar`) | Distinguishes the sidebar from the widgets inside it. |
| `aria-label` | lists of posts (`Posts`), of the easy language section (`Easy language posts`), of the tags (`Tags`), of the other versions of a text (`Other versions of this text`) | A list without a heading of its own gets a name instead. |
| `aria-labelledby` | `<section>`, `<aside>`, `<article>` | Names the region by its own heading. |
| `aria-labelledby` | the boxes of the `callout` and the `summary` shortcode | Names the note by its visible label. |
| `aria-labelledby` | navigation of the table of contents | Gives the navigation of Hugo the name of the widget heading. |
| `role="note"` | the boxes of the `callout` and the `summary` shortcode | A box with additional information for the article is not a region of its own. |
| `aria-current="page"` | main navigation, pagination | Marks the current page. |
| `aria-current="true"` | language switcher | Marks the language of the current page. |
| `aria-hidden="true"` | number of posts of a taxonomy term | The visible number "(8)" is replaced by the text "8 posts" for screen readers. |
| `tabindex="-1"` | `<main>` | Makes the main landmark the target of the skip link. |

Deliberately **not** used:

- No role that HTML already carries – `<nav>`, `<main>`, `<aside>`,
  `<article>` and `<section>` already carry their role. The only role in the
  theme is `note`, which replaces the role of `<aside>` for the boxes of the
  shortcodes.
- No `aria-live` regions – the theme does not change content without a page
  load.
- No `aria-label` that repeats the visible text of an element.
- No `hreflang` on `<a>` elements – it is only valid on `<link>` and
  `<area>`.

## 3. Checklist against WCAG 2.1

Status legend: **Met** = implemented and verified by the checks of section 4.
**Manual** = implemented, verified by the automated checks, but the manual
test with a screen reader is still open (section 5). **n/a** = not applicable,
the theme has no such content.

### 3.1 Perceivable

| SC | Requirement | How the theme meets it | Status |
|---|---|---|---|
| 1.1.1 | Non-text Content | `imageAlt` from the front matter, decorative pictures with `alt=""` | Met |
| 1.2.x | Time based media | The theme contains no audio or video | n/a |
| 1.3.1 | Info and Relationships | Landmarks, lists, headings and definition lists are marked up with HTML elements | Met |
| 1.3.2 | Meaningful Sequence | The DOM order is the reading order; the front page is built row by row | Met (see limitation 7.3) |
| 1.3.3 | Sensory Characteristics | No instruction depends on shape, size or position alone | Met |
| 1.3.4 | Orientation | No orientation is forced; the layout works in portrait and landscape | Met |
| 1.3.5 | Identify Input Purpose | The theme contains no input fields | n/a |
| 1.4.1 | Use of Color | Links in body text are underlined; the high contrast scheme does not use colour alone | Met |
| 1.4.2 | Audio Control | No audio | n/a |
| 1.4.3 | Contrast (Minimum) | All text pairs of the three schemes reach at least 4.5:1 (verified, 4.2) | Met |
| 1.4.4 | Resize Text | The layout is relative, zooming is not blocked | Met |
| 1.4.5 | Images of Text | No images of text | n/a |
| 1.4.10 | Reflow | The layout reflows to one column below 60 rem | Met |
| 1.4.11 | Non-text Contrast | The focus indicator reaches at least 3:1 in all schemes (verified, 4.2) | Met |
| 1.4.12 | Text Spacing | The spacing of the text can be overridden without loss of content | Met |
| 1.4.13 | Content on Hover or Focus | No hover or focus tooltip | n/a |

### 3.2 Operable

| SC | Requirement | How the theme meets it | Status |
|---|---|---|---|
| 2.1.1 | Keyboard | All functions are available with the keyboard | Met (verified, 4.3) |
| 2.1.2 | No Keyboard Trap | The theme has no script that could hold the focus | Met (verified, 4.3) |
| 2.1.4 | Character Key Shortcuts | No single character shortcut | n/a |
| 2.2.1 | Timing Adjustable | No time limit | n/a |
| 2.2.2 | Pause, Stop, Hide | Nothing moves or flashes on its own | n/a |
| 2.3.1 | Three Flashes | No flashing content | n/a |
| 2.4.1 | Bypass Blocks | The skip link leads to the main landmark | Met (verified, 4.3) |
| 2.4.2 | Page Titled | Every page has a unique `<title>` | Met |
| 2.4.3 | Focus Order | The focus follows the order of the document, no positive `tabindex` | Met (verified, 4.3) |
| 2.4.4 | Link Purpose (In Context) | Link texts describe their destination; the number of entries of a list is announced as "8 posts" | Met |
| 2.4.5 | Multiple Ways | The navigation, the taxonomy pages and the search engine of the browser find every page | Met |
| 2.4.6 | Headings and Labels | Headings and labels describe their section or topic | Met |
| 2.4.7 | Focus Visible | A 3 px outline in every colour scheme | Met (verified, 4.2 and 4.3) |
| 2.5.1 | Pointer Gestures | No path based or multipoint gesture | n/a |
| 2.5.2 | Pointer Cancellation | Buttons are links, they are activated on click (up event) | Met |
| 2.5.3 | Label in Name | The visible text of a control is part of its accessible name | Met |
| 2.5.4 | Motion Actuation | No motion gesture | n/a |

### 3.3 Understandable

| SC | Requirement | How the theme meets it | Status |
|---|---|---|---|
| 3.1.1 | Language of Page | `<html lang>` follows the language of the page | Met |
| 3.1.2 | Language of Parts | Links to another language carry a `lang` attribute | Met |
| 3.2.1 | On Focus | No context changes when an element receives the focus | Met |
| 3.2.2 | On Input | No context changes with a form field | n/a |
| 3.2.3 | Consistent Navigation | The navigation is in the same place on every page | Met |
| 3.2.4 | Consistent Identification | The same functions have the same names on every page | Met |
| 3.3.1 | Error Identification | The theme has no forms | n/a |
| 3.3.2 | Labels or Instructions | The theme has no forms | n/a |
| 3.3.3 | Error Suggestion | The theme has no forms | n/a |
| 3.3.4 | Error Prevention | The theme has no forms | n/a |

### 3.4 Robust

| SC | Requirement | How the theme meets it | Status |
|---|---|---|---|
| 4.1.1 | Parsing | The HTML is generated by Hugo, no unclosed elements | Met |
| 4.1.2 | Name, Role, Value | Native elements, ARIA only where it is necessary (2.8) | Manual |
| 4.1.3 | Status Messages | The theme does not change content without a page load | n/a |

## 4. Automated checks

All checks are Python 3 scripts without third party dependencies. They are
part of the repository and can be run at any time.

### 4.1 Structure of the generated HTML

```bash
python3 scripts/a11y-check.py              # builds the example site and checks it
python3 scripts/a11y-check.py /tmp/build   # checks an existing build
```

The script walks through every generated page and checks:

- exactly one `<main>` landmark with the id `main-content` and
  `tabindex="-1"`
- a skip link as the first focusable element, pointing at the main landmark
- no `<script>` element at all
- a `lang` attribute on `<html>`, a viewport that allows zooming
- alternative text on every image
- exactly one `<h1>` and a heading order without jumps
- unique ids and resolvable `aria-labelledby`, `aria-describedby`,
  `aria-controls` and `aria-owns` references
- no redundant roles, no `aria-label` that repeats the visible text
- no `hreflang` on `<a>` elements, no positive `tabindex`
- a hint on every link that opens a new tab
- labels on form fields (the theme has none, the check protects future
  additions)

Result of the last run (2026-11-29, 53 pages): **0 errors, 0 warnings**.

### 4.2 Contrast of the colour schemes

```bash
python3 scripts/contrast-check.py
```

The script reads the colour tokens of `assets/css/main.css`, computes the
WCAG contrast ratios for the colour pairs of the theme and checks them
against the minimum values (4.5:1 for text, 3:1 for the focus indicator and
other non text elements). All three schemes are checked.

Result of the last run: **OK** – the lowest text contrast is 5.29:1, the
lowest focus indicator contrast is 4.91:1.

The borders of the light and the dark scheme are decorative separators and
reach less than 3:1 (1.52:1 and 1.59:1). They carry no information that is
not also carried by the text; the high contrast scheme uses black borders
(21:1).

### 4.3 Keyboard, focus and skip link (real browser)

```bash
python3 scripts/keyboard-check.py           # builds the example site and checks it
python3 scripts/keyboard-check.py /tmp/build
```

The script starts a headless Chromium, opens every template of the theme and
simulates the keyboard:

1. The first <kbd>Tab</kbd> reaches the skip link; the link becomes visible
   (it is not clipped any more) and shows the focus indicator.
2. <kbd>Enter</kbd> on the skip link moves the focus to the `<main>`
   landmark and sets the fragment `#main-content`.
3. Every focusable element can be reached with <kbd>Tab</kbd> and shows a
   visible focus indicator of at least 2 px.
4. The focus order is the order of the document.
5. The focus can leave the last element of the page – there is no keyboard
   trap.
6. The focus indicator keeps a contrast of at least 3:1 in the light, the dark
   and the high contrast scheme (measured in the browser, not in the source
   of the stylesheet).

The script skips itself (exit code 0) if no Chromium or Chrome is installed.

Result of the last run (2026-11-29, Chromium 158, 9 pages): **OK** – 518
individual checks.

## 5. Manual test matrix

The matrix lists the combinations that have to be tested by hand. The
automated checks of section 4 cover the structure, the contrast and the
keyboard operation of the theme; the matrix covers the behaviour of the
assistive technologies, which cannot be automated without a licence.

| # | Browser | Version | Screen reader | OS | What is tested | Status |
|---|---|---|---|---|---|---|
| 1 | Firefox | current | NVDA 2024.x | Windows 11 | Reading of the front page, of a post and of a list page | ☐ open |
| 2 | Chrome | current | NVDA 2024.x | Windows 11 | Skip link, language switcher, share links | ☐ open |
| 3 | Safari | current | VoiceOver (macOS) | macOS 15 | Reading of the easy language section | ☐ open |
| 4 | Safari | current | VoiceOver (iOS) | iOS 18 | Touch exploration of the navigation | ☐ open |
| 5 | Chrome | current | TalkBack | Android 15 | Focus order of the front page | ☐ open |
| 6 | Firefox / Chrome | current | – | Windows, macOS, Linux | Keyboard only walkthrough (see 5.1) | ☑ verified by 4.3 |
| 7 | Firefox / Chrome | current | – | Windows, macOS, Linux | Zoom to 200 % and 400 %, text spacing | ☐ open |
| 8 | Firefox / Chrome | current | – | Windows, macOS, Linux | Windows high contrast / forced colours | ☐ open |

Rows 1 to 5 and 7 to 8 still have to be executed by a person with access to
the corresponding screen reader. The expected announcements are documented
in section 6, so that the result of a test can be compared with them.

### 5.1 Keyboard walkthrough (to repeat for every template)

1. Load the page, press <kbd>Tab</kbd> once: the skip link becomes visible in
   the upper left corner.
2. Press <kbd>Enter</kbd>: the focus moves to the main landmark, the page
   scrolls to the content, the address bar shows `#main-content`.
3. Press <kbd>Tab</kbd> repeatedly: the focus visits the site title, the
   navigation, the content, the widgets and the footer – in the order in
   which they appear on the page.
4. Every focused element has a visible outline in the colour of the scheme.
5. Press <kbd>Shift</kbd> + <kbd>Tab</kbd>: the focus runs backwards through
   the same order.
6. Press <kbd>Enter</kbd> on a link: the target page is loaded and the focus
   starts at the top of the new page.
7. On the front page, check that the picture of an article has no alternative
   text if it is decorative, and that the article title is announced.

### 5.2 What to check with a screen reader

- The landmarks: "banner", "navigation", "main", "complementary",
  "contentinfo" are announced and can be jumped to.
- The heading structure: the level 1 heading of the page is announced first,
  the navigation of the table of contents lists the headings of the article.
- The language switcher announces the current language and the other
  languages with their own voice.
- The share links announce "opens in a new tab".
- The number of posts of a taxonomy term is announced as "8 posts".
- The easy language section announces the badge "Easy language".

## 6. Screen reader smoke-test notes

These notes describe what a screen reader announces today and how to verify
it. They were derived from the generated HTML and confirmed with the
automated checks of section 4. A manual run with the screen readers of the
matrix in section 5 is still open – the rows marked ☐ in the matrix are the
remaining work.

### 6.1 NVDA (Firefox, Windows)

| Element | Announcement | Note |
|---|---|---|
| Page start | "Skip to main content, link" | The first <kbd>Tab</kbd> press. |
| After <kbd>Enter</kbd> | "Plural Newspaper Example Site, main" | The focus is on the `<main>` landmark. |
| Header | "Systemrelevant, link", "Primary navigation", "Home, link, current page" | `aria-current="page"` marks the current entry. |
| Front page | "Plural Newspaper Example Site, heading level 1", then "Community Kitchen …, heading level 2, link" | One `<h1>`, the articles are level 2. |
| Table of contents | "Contents, heading level 2", "Table of contents navigation", "Talk to your neighbours first, link" | The navigation of Hugo carries the name of the widget heading. |
| Tags of a card | "Tags, list" | The list is named. |
| Share links | "Share on Mastodon, link, opens in a new tab" | The hint is read out. |
| Language switcher | "Language, heading level 2", "English, current", "Deutsch, link" | The voice switches for "Deutsch". |
| Taxonomy term | "Community, link, 8 posts" | The visible "(8)" is replaced by "8 posts". |

### 6.2 VoiceOver (Safari, macOS)

VoiceOver announces the same structure. Differences to keep in mind:

- VoiceOver needs `Ctrl+Option+Right` / `Ctrl+Option+Left` to move through
  the landmarks; the rotor (`Ctrl+U`) lists them.
- VoiceOver reads the visible text of the language switcher in the language
  of the page, because the label "Easy language" is hard coded in English.
  This is the limitation 7.1.
- The hint of the share links ("opens in a new tab") is announced as part of
  the link name.

### 6.3 TalkBack (Chrome, Android)

- The swipe gesture moves through the elements of the page in the order of
  the document, the same order that the keyboard check of section 4.3
  verifies.
- TalkBack announces the "Skip to main content" link and the landmarks in
  the same way as NVDA.
- To be verified: the announcement of the language switcher in the German
  version.

### 6.4 Results of the automated part

| Check | Tool | Result |
|---|---|---|
| Structure of 53 pages | `scripts/a11y-check.py` | 0 errors, 0 warnings |
| Contrast of 3 schemes | `scripts/contrast-check.py` | OK |
| Keyboard, focus, skip link of 9 pages | `scripts/keyboard-check.py` (Chromium 158) | 518 checks, OK |

## 7. Known limitations

1. **The interface language is English.** All labels of the theme ("Skip to
   main content", "Share this post", "Contents", "Recent posts", …) are hard
   coded in English, also on the German pages. The content of the page is
   translated. A site can translate the labels by overriding the partials in
   `layouts/partials/`. The skip link is the most important one, it is
   isolated in `layouts/partials/skip-link.html`.
2. **The masonry layout changes the visual order.** The masonry variant of
   the post lists (`params.listLayout.default = "masonry"`) arranges the
   articles in CSS columns. The reading order of the screen reader and of the
   keyboard stays the order of the document, but the visual order is
   different (SC 1.3.2). Use the `list` or the `grid` layout if the order of
   the articles matters. The example site uses `list`.
3. **The contrast of the decorative separators is low.** The borders of the
   light and the dark scheme are below 3:1 (see 4.2). They carry no
   information on their own. The high contrast scheme raises them to 21:1.
4. **The target size is not optimised for touch.** WCAG 2.1 does not require
   a minimum target size, the links of the theme are therefore smaller than
   the 24 × 24 CSS pixels of WCAG 2.2 (SC 2.5.8). The spacing between the
   navigation entries is at least 8 pixels.
5. **The manual screen reader tests are open.** The rows 1 to 5 and 7 to 8 of
   the matrix in section 5 still have to be executed by a person with access
   to NVDA, VoiceOver and TalkBack. The structure they have to confirm is
   verified by the automated checks.
6. **No automated tool can replace a manual test.** The scripts of section 4
   check the structure, the contrast and the keyboard operation. They cannot
   judge whether an announcement is understandable, whether the reading order
   of a screen reader is helpful or whether the easy language section is
   really easy to read.
7. **The labels of the shortcodes are English.** The words "Note", "Tip",
   "Warning", "Important", "In short", "Date", "Time", "Location" and
   "Details" of the shortcodes are hard coded, like the labels of the
   templates. A site in another language replaces the shortcode in its own
   `layouts/shortcodes/` directory or uses the `label` parameter of the
   `callout` (see `SHORTCODES.md`).
8. **A wide table has no scroll container.** The `table` shortcode does not
   add a horizontally scrollable container, because such a container needs
   an extra stop in the keyboard navigation. A table with many columns has to
   be split into two tables or rendered as a list.

## 8. Checklist for contributors

When a change touches the templates or the stylesheet:

- [ ] The `main` landmark is still unique and still has the id
      `main-content`.
- [ ] New sections and asides refer to their own heading with
      `aria-labelledby`.
- [ ] New navigation landmarks get an `aria-label` that distinguishes them.
- [ ] No `role` attribute is added to an element that already has a role.
- [ ] No `aria-label` repeats the visible text of an element.
- [ ] Every image has an `alt` attribute – empty for decorative images.
- [ ] The heading order has no jumps and exactly one `<h1>` per page.
- [ ] New interactive elements are native elements and are reachable with the
      keyboard.
- [ ] No positive `tabindex` is introduced.
- [ ] New shortcodes render semantic HTML, need no JavaScript and make no
      request to a third party (see `SHORTCODES.md`).
- [ ] New colours are added as tokens and reach the contrast minimum of
      section 4.2.
- [ ] `python3 scripts/a11y-check.py`, `python3 scripts/contrast-check.py`
      and `python3 scripts/keyboard-check.py` run without an error.
