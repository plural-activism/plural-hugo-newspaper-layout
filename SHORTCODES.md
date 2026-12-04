<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Shortcodes

This document describes the shortcodes of the **Plural Newspaper** theme: the
needs they cover, how they are used, and what they render.

## 1. Principles

The shortcodes follow the rules of the theme:

1. **Zero JavaScript.** A shortcode renders HTML and CSS. Nothing needs a
   script, a cookie or a download.
2. **Accessible by default.** Every shortcode renders semantic HTML: a
   `<figure>` for a picture, a `<dl>` for the details of an event, a
   `<time>` element with a machine readable date, a `<dfn>` for a term. ARIA
   is only used where HTML has no equivalent.
3. **Markdown first.** The content of a shortcode is Markdown. Lists, links,
   emphasis and pictures work as usual.
4. **Plain configuration.** A shortcode is configured with parameters, not
   with a separate configuration file. The theme does not add a `params.*`
   switch for every shortcode.
5. **Predictable output.** The markup of a shortcode is stable: the same
   shortcode with the same parameters renders the same HTML on every page.
   This is what makes the output testable (`scripts/a11y-check.py`).

## 2. Discovery: what the content needs

### 2.1 How the needs were identified

The list of shortcodes was not guessed. Three sources were read:

| Source | What it contributes |
|---|---|
| `exampleSite/content/` | The recurring elements of the articles of an information site: deadlines, public meetings, pictures, words that need an explanation, links to forms. |
| The templates of the theme | What the front matter can already express (title, description, picture, tags, glossary) and what it cannot. |
| `PLANNING.md` (§3.4), `README.md`, `ACCESSIBILITY.md` | The goals of the theme: plain language, easy language, accessibility without JavaScript, documentation that a site can build on. |

### 2.2 Gaps in the content model

| Gap | Where it appears in the example content | Consequence without a shortcode |
|---|---|---|
| A passage that needs attention (a deadline, a warning, a tip) | "Residents have until June 15 to submit feedback …" | Bold text or a blockquote – neither is marked up as an aside, and both are hard to skip over. |
| A picture inside the text with a caption and a credit | The theme has a picture for the front page, but none for the body of an article | A picture in the body has no caption, or the caption is written as a paragraph below it. |
| A word that needs an explanation where it is used | "Public consultation", "quiet hours" | The explanation is repeated on every page, or the reader has to look it up in a glossary at the end of the article. |
| The date, the time and the place of an event | Public meetings, deadlines, opening hours | A date is written as text: a screen reader cannot recognise it as a date, and a calendar cannot use it. |
| A link that the reader should not miss | "Give your feedback", "Download the petition" | A link in a paragraph – it disappears in the flow of the text. |
| A short summary at the top of an article | Every article of an information site | The summary is an ordinary paragraph; it is not distinguishable from the rest of the text. |
| A table of values | Opening hours, fees, contact data | A Markdown table has no caption and no scope for the column headers – both are needed for a screen reader. |

### 2.3 Candidates and the decision

| Shortcode | Need it covers | Example | Decision |
|---|---|---|---|
| `callout` | A passage that needs attention | `{{< callout type="warning" title="Deadline" >}}` | **MVP** |
| `summary` | A short summary at the top of an article | `{{< summary title="In short" >}}` | **MVP** |
| `figure` | A picture in the text with caption and credit | `{{< figure src="images/noise-ordinance.svg" alt="Illustration of a siren" >}}` | **MVP** |
| `term` | A word that needs an explanation where it is used | `{{< term "quiet hours" "the period between 10 pm and 6 am" >}}` | **MVP** |
| `event` | Date, time and place of an event | `{{< event date="2026-06-12" time="18:00" location="Community centre" >}}` | **MVP** |
| `button` | A link that the reader should not miss | `{{< button href="https://example.org/noise-feedback" >}}` | **MVP** |
| `table` | A table of values with a caption | `{{< table caption="Opening hours" >}}` | **MVP** |
| `details` | A list of key and value pairs (fees, contact data) | `{{< details label="Fees" value="Free" >}}` | Later – the `event` shortcode and Markdown tables cover the known cases. |
| `gallery` | Several pictures in a row | `{{< gallery >}}` | Later – needs a layout decision and a decision about the size of the pictures. |
| `video` | A video from a video platform | `{{< video id="…" >}}` | **Rejected** – a third party request breaks the performance budget of `PERFORMANCE.md` (0 third party requests) and the rule of zero JavaScript. A link to the video is the alternative. |
| `map` | A map of a place | `{{< map address="…" >}}` | **Rejected** – same reason as `video`: a third party request. |
| `comments` | Comments of the readers | `{{< comments >}}` | **Rejected** – needs JavaScript and a third party service. |

Section 3 shows every shortcode of the MVP set with its parameters, its
output and a complete example. The example site of the theme uses the
shortcodes in real articles (`exampleSite/content/posts/noise-ordinance.md`,
`exampleSite/content/posts/public-transport-campaign.md`,
`exampleSite/content/easy/legal-help-simple.md`) and shows all of them on
one page (`exampleSite/content/shortcodes.md`).

### 2.4 What was deliberately left out

- **No shortcode for a heading.** Markdown headings are enough, and a heading
  in a shortcode does not appear in the table of contents.
- **No shortcode for a link.** A link is a link. The `button` shortcode only
  changes the *appearance* of a link.
- **No shortcode for a quote.** Markdown has blockquotes, and the theme
  styles them.

## 3. The shortcodes

All shortcodes are in `layouts/shortcodes/` of the theme. A site can replace
one of them with its own version (see section 5).

### 3.1 `callout`

A box for a note, a tip, a warning or an important information.

```text
{{< callout type="warning" title="Deadline" >}}
The comments have to be sent **before 15 June 2026**.
{{< /callout >}}
```

| Parameter | Values | Default | Meaning |
|---|---|---|---|
| `type` | `note`, `tip`, `warning`, `important` | `note` | The kind of the box. An unknown value stops the build. |
| `title` | text | – | A second line below the label, e.g. "Deadline". |
| `label` | text | the name of the type | Replaces the visible label, e.g. for a site in another language. |

The content is Markdown.

```html
<aside class="content-callout content-callout--warning" role="note" aria-labelledby="callout-1">
  <p class="content-callout__label" id="callout-1">Warning</p>
  <p class="content-callout__title">Deadline</p>
  <div class="content-callout__body">
    <p>The comments have to be sent <strong>before 15 June 2026</strong>.</p>
  </div>
</aside>
```

**Accessibility.** The type is written as text in the box, so the meaning
never depends on the colour alone. The box has the role `note`: it is
additional information for the article and not a region of its own. The
label is the accessible name of the box.

### 3.2 `summary`

The "in short" box at the top of an article.

```text
{{< summary title="In short" >}}
The council collects feedback on the new noise rules until 15 June 2026.
{{< /summary >}}
```

| Parameter | Values | Default | Meaning |
|---|---|---|---|
| `title` | text | `In short` | The heading of the box. |

```html
<aside class="content-summary" role="note" aria-labelledby="summary-1">
  <h2 class="content-summary__title" id="summary-1">In short</h2>
  <div class="content-summary__body">
    <p>The council collects feedback on the new noise rules until 15 June 2026.</p>
  </div>
</aside>
```

**Accessibility.** The title is a heading of level two, so that the box
appears in the outline of the article. Use the summary at the top of the
article: a heading of level two in the middle of the text changes the order
of the headings.

### 3.3 `figure`

A picture inside the text, with a caption and an optional credit.

```text
{{< figure src="images/noise-ordinance.svg"
           alt="Illustration of a siren"
           caption="The new noise rules apply from 1 July 2026."
           credit="Illustration: Plural Activism" >}}
```

| Parameter | Values | Default | Meaning |
|---|---|---|---|
| `src` | path or URL | – | The picture (required). |
| `alt` | text | – | The alternative text (required). An empty value marks the picture as decorative. |
| `caption` | text | – | The caption below the picture. |
| `credit` | text | – | The credit (author, licence, source). |

The source is resolved like the picture of the front page: first as a
resource of the page (page bundle), then as an asset of the site or of the
theme, then as a plain URL or path.

```html
<figure class="content-figure">
  <img class="content-figure__image" src="/images/noise-ordinance.svg" alt="Illustration of a siren" loading="lazy" decoding="async">
  <figcaption class="content-figure__caption">
    <span class="content-figure__text">The new noise rules apply from 1 July 2026.</span>
    <span class="content-figure__credit">Illustration: Plural Activism</span>
  </figcaption>
</figure>
```

**Accessibility.** The `alt` parameter is required – a build without it
stops, so that a picture never reaches the site without a decision about
its alternative text. Use an empty `alt` for a decorative picture. The
picture is loaded lazily (`loading="lazy"`).

### 3.4 `term`

An explanation of a word where the word is used.

```text
{{< term "quiet hours" "the period between 10 pm and 6 am" >}}
```

| Parameter | Values | Default | Meaning |
|---|---|---|---|
| 1 | text | – | The term (required). |
| 2 | text | – | The definition. It may be left out if the term is in the glossary of the page. |

The parameters can also be named: `{{< term term="quiet hours" definition="the period between 10 pm and 6 am" >}}`.

If the front matter of the page lists the same word in its `glossary`, the
word links to that entry instead of repeating the definition:

```toml
[[glossary]]
term = "Public consultation"
definition = "A process where residents can provide feedback on planned decisions."
```

```html
<a class="content-term content-term--link" href="#glossary-public-consultation"><dfn>Public consultation</dfn></a>
```

Without a glossary entry the definition is written next to the word:

```html
<dfn class="content-term">quiet hours</dfn> <span class="content-term__definition">(the period between 10 pm and 6 am)</span>
```

**Accessibility.** `<dfn>` marks the word that is explained, and the
explanation follows in the reading order – no script is needed to show it
on a mouse click. The link to the glossary is only rendered when the page
really shows the glossary (a post, not an easy-language page and not a
static page).

### 3.5 `event`

The date, the time and the place of an event.

```text
{{< event date="2026-06-12"
         time="18:00 – 20:00"
         location="Community centre, Elm Street 4"
         title="Public meeting on the noise rules"
         link="https://example.org/noise-meeting"
         linkText="Agenda and registration" >}}
```

| Parameter | Values | Default | Meaning |
|---|---|---|---|
| `date` | `YYYY-MM-DD` | – | The date (required). A date in another format stops the build. |
| `time` | text | – | The time, e.g. `18:00 – 20:00`. |
| `location` | text | – | The place. |
| `link` | URL | – | A link to more information. |
| `linkText` | text | `More information` | The text of the link. |
| `title` | text | – | A heading above the details. |

```html
<div class="content-event">
  <p class="content-event__title">Public meeting on the noise rules</p>
  <dl class="content-event__details">
    <dt>Date</dt>
    <dd><time datetime="2026-06-12">12 June 2026</time></dd>
    <dt>Time</dt>
    <dd>18:00 – 20:00</dd>
    <dt>Location</dt>
    <dd>Community centre, Elm Street 4</dd>
    <dt>Details</dt>
    <dd><a class="content-event__link" href="https://example.org/noise-meeting">Agenda and registration</a></dd>
  </dl>
</div>
```

**Accessibility.** The date is rendered in a `<time>` element with the
machine readable value in the `datetime` attribute. The pairs of label and
value are a description list, so that a screen reader announces "Date:
12 June 2026".

### 3.6 `button`

A prominent link, for example to a form or a download.

```text
{{< button href="https://example.org/noise-feedback" >}}
Give your feedback
{{< /button >}}
```

| Parameter | Values | Default | Meaning |
|---|---|---|---|
| `href` | URL | – | The target of the link (required). The first positional parameter works as well. |
| `external` | `true`, `false` | `false` | Opens the link in a new tab. |
| `label` | text | the text between the tags | The text of the link. |

```html
<a class="content-button" href="https://example.org/noise-feedback">Give your feedback</a>
```

**Accessibility.** The button is a link and not a form control: it navigates
to another page. A link that opens a new tab (`external="true"`) carries the
hint "(opens in a new tab)" for screen reader users.

### 3.7 `table`

A table of values with a caption.

```text
{{< table caption="Opening hours of the community centre" >}}
| Day | Morning | Afternoon |
| --- | --- | --- |
| Monday | closed | 14:00 – 18:00 |
| Tuesday | 9:00 – 12:00 | 14:00 – 18:00 |
| Wednesday | 9:00 – 12:00 | closed |
{{< /table >}}
```

| Parameter | Values | Default | Meaning |
|---|---|---|---|
| `caption` | text | – | The caption of the table. It is recommended. |

The content is a Markdown table – the shortcode holds exactly one table. The
shortcode adds what a Markdown table does not have: the caption and the
scope of the column headers.

```html
<table class="content-table">
  <caption>Opening hours of the community centre</caption>
  <thead>
    <tr><th scope="col">Day</th><th scope="col">Morning</th><th scope="col">Afternoon</th></tr>
  </thead>
  <tbody>
    <tr><td>Monday</td><td>closed</td><td>14:00 – 18:00</td></tr>
  </tbody>
</table>
```

**Accessibility.** The caption is the first child of the table, the column
headers carry the scope `col`. A table without a caption is announced by a
screen reader without a name – keep the caption short and describe the
values, not the topic of the article.

## 4. Rules for writing

- **One idea per box.** A callout with three paragraphs is a section.
- **Keep the label.** The type of a callout and the title of a summary are
  visible text. Do not remove them with CSS – they are the accessible name
  of the box.
- **Alternative texts are decisions.** Every picture needs a text that says
  what the picture shows, or an empty text if the picture is decorative.
- **Links say where they lead.** "Give your feedback" is better than
  "here", also in a button.
- **Headings belong to the article.** A heading inside a shortcode does not
  appear in the table of contents of the article.
- **Tables stay narrow.** A table with more than about six columns is hard
  to read on a small screen; the theme does not add a scroll container,
  because a scroll container needs an extra stop in the keyboard navigation.

## 5. Overriding and extending

The shortcodes are ordinary Hugo templates. A site replaces one of them by
putting a file with the same name into its own `layouts/shortcodes/`
directory:

```text
layouts/shortcodes/callout.html   # the version of the site
```

Two partials of the theme are used by the shortcodes and can be reused in
an own version:

| Partial | Purpose |
|---|---|
| `partials/image-source.html` | Resolves the source of a picture (page resource, site or theme asset, URL). Returns the URL and the size of the picture. |
| `partials/shortcode/unique-id.html` | Returns an id that is unique on the page. The counter lives in the store of the page. |
| `partials/shortcode/has-glossary.html` | Returns true when the page shows the glossary. |

## 6. Known limitations and follow-ups

- **The labels are English.** The words "Note", "Tip", "Warning",
  "Important", "In short", "Date", "Time", "Location" and "Details" are
  hard coded, like the other texts of the interface of the theme. A site in
  another language replaces the shortcode in its own `layouts/shortcodes/`
  directory, or uses the `label` parameter of the `callout`.
- **A heading in a shortcode is not in the table of contents.** Hugo builds
  the table of contents from the Markdown of the article, before the
  shortcodes are rendered.
- **A table has no scroll container.** A very wide table needs a few
  columns less, or a different layout.
- **The `details` shortcode is not implemented yet.** It is the next
  candidate: a list of key and value pairs for fees, contact data or
  opening hours.
- **No video, no map, no comments.** All three need a third party request
  or JavaScript, and both break the rules of the theme.
