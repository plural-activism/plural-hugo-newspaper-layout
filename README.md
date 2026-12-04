# Plural Newspaper - A hugo theme

This is an open-source hugo theme for blogs and informational websites. It is designed to be simple, clean, and easy to use. It is also responsive, meaning it will look great on all devices. The theme is design from the ground up to be accessiable, fast and lightweight. It uses minimal JavaScript and CSS, and it is optimized for performance. It follows the [treblesand colorscheme](https://treblesand.dreamwidth.org/). The mainlayout is a newspaper-style layout, similar to [Hugo Xmag](https://www.gohugothemes.com/theme/yihui-hugo-xmag/), with a sidebar for navigation and a main content area for articles. The theme also includes support for tags and categories, making it easy to organize your content.

## License

This theme is licensed under the GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later). See [`LICENSE`](LICENSE) for the full text.

## Contributing

Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request.

## Accessibility

The theme targets [WCAG 2.1 Level AA](https://www.w3.org/TR/WCAG21/).
[`ACCESSIBILITY.md`](ACCESSIBILITY.md) documents how the baseline is
implemented, the checklist against the success criteria, the manual test
matrix and the known limitations.

## Performance

The theme ships **without JavaScript** and loads every resource from its own
server. [`PERFORMANCE.md`](PERFORMANCE.md) documents the measurement
methodology, the budgets and how they are enforced.

Three scripts verify the parts that can be checked automatically (Python 3,
no third party dependencies):

```bash
python3 scripts/a11y-check.py        # structure of the generated pages
python3 scripts/contrast-check.py    # contrast of the colour schemes
python3 scripts/keyboard-check.py    # keyboard, focus and skip link (headless Chromium)
python3 scripts/perf-check.py        # performance budgets (bytes and response time)
```

The same checks run in continuous integration (`.github/workflows/ci.yml`).

## Features

- **General**
  - Built with hugo, a static site generator
  - Easy to customize and extend
  - Supports markdown content
  - Built-in support for tags and categories
  - Responsive design
  - Clean and simple layout
- **Accessibility**
  - The theme follows the WCAG 2.1 AA baseline: landmarks, a skip link, keyboard navigation and a visible focus indicator in all three colour schemes.
  - The theme works completely without JavaScript.
  - Three color schemes (light, dark, high contrast)
  - Support for keyboard navigation
  - ARIA is only used where HTML has no equivalent
  - Support for "easy language" content
  - The baseline, the checklist, the test matrix and the known limitations are documented in [`ACCESSIBILITY.md`](ACCESSIBILITY.md).
- **Layout features**
  - Newspaper-style front page: three rows of three articles with pictures, headline, category and description
  - Multilingual: every page can have translations (easy language included), switchable via a sidebar widget
  - Multiple layout options (list, grid, masonry)
  - Supports both static sites and blog posts
  - Dedicated landing page template
  - Customizable header and footer
  - Support for custom widgets and for shortcodes (boxes, summaries, pictures with a caption, definitions, dates, prominent links, tables)
  - Built-in support for social media sharing
- **Developer Features**
  - Uses Github Actions for continuous integration, testing and deployment
  - Uses Hugo's built-in testing framework for unit and integration tests
  - Follows best practices for Hugo theme development
  - Uses Lighthouse for performance and accessibility testing
  - Uses WebPageTest for performance testing
  - Uses Dependabot for dependency management and security updates

### Developer setup

The checks of the repository run with the standard library of Python 3 – there
is no JavaScript toolchain:

```bash
hugo --source exampleSite --minify --destination /tmp/build   # build
python3 scripts/a11y-check.py /tmp/build                      # accessibility
python3 scripts/contrast-check.py                             # accessibility
python3 scripts/keyboard-check.py /tmp/build                  # accessibility
python3 scripts/perf-check.py                                 # performance budgets
```

## Installation

To install the Plural Newspaper theme, follow these steps:

1. Clone the repository into your hugo site's `themes` directory:

   ```bash
   git clone https://github.com/plural-activism/plural-hugo-newspaper-layout.git themes/plural-hugo-newspaper-layout
    ```

2. Add the following line to your site's `config.toml` file:

    ```toml
    theme = "plural-hugo-newspaper-layout"
    ```

3. Customize the theme by editing the `config.toml` file and adding your content to the `content` directory.

## Front page

The front page (`layouts/index.html`) renders a newspaper layout: three rows of three
articles. The first row shows a picture on every article and puts the biggest headline in
the middle column, the second row shows pictures on the outer articles only, the third row
is text only. Below `48rem` the front page turns into a plain list with title, category and
description.

```toml
[params.frontPage]
  # Articles per front page – three rows of three articles.
  perPage = 9
```

Pictures are taken from the `image` front matter key. It may point to a page resource
(a page bundle), to an asset of the site or the theme, or to a plain URL. `imageAlt`
holds the alternative text; an empty value marks the picture as decorative. Articles
without an `image` key use the theme placeholder `assets/images/placeholder.svg`.

```toml
+++
title = "Community Kitchen Opens on Weekends"
description = "Neighbors organize shared meals and mutual support every weekend."
image = "images/community-kitchen.svg"
imageAlt = "Illustration of plates on a shared table"
+++
```

## Multilingual

The theme uses [Hugo's multilingual mode](https://gohugo.io/content-management/multilingual/).
Every page can have translations, and readers can switch between them with the
**language switcher** widget in the sidebar (`language_switcher` in
`params.widgets.sidebar`).

Configure the languages in your site configuration:

```toml
defaultContentLanguage = "en"

[languages]
  [languages.en]
    label = "English"
    locale = "en-us"
    weight = 1

  [languages.de]
    label = "Deutsch"
    locale = "de-de"
    weight = 2
```

Translations are grouped by Hugo:

- by file name — `content/posts/community-kitchen.md` and
  `content/posts/community-kitchen.de.md` are translations of each other
- by the `translationKey` front matter — use it to link the easy-language
  version of a text to its regular wording:

```toml
+++
title = "Community Kitchen: Easy Language"
translationKey = "community-kitchen"
+++
```

The switcher lists the translations of the current page. If a page has no
translation, the widget links to the matching page, its section or the home page
of the other language. The label of the easy-language version is configurable
with `params.easyLanguage.label`, the section that holds the easy-language
versions with `params.easyLanguage.section`.

## Shortcodes

The theme comes with shortcodes for the elements that keep coming back in the
articles of an information site:

| Shortcode | Purpose |
|---|---|
| `callout` | A box for a note, a tip, a warning or an important information |
| `summary` | The "in short" box at the top of an article |
| `figure` | A picture in the text with a caption and a credit |
| `term` | An explanation of a word where the word is used |
| `event` | The date, the time and the place of an event |
| `button` | A prominent link, for example to a form |
| `table` | A table of values with a caption |

```text
{{< callout type="warning" title="Deadline" >}}
The comments have to be sent **before 15 June 2026**.
{{< /callout >}}
```

The shortcodes render semantic HTML, work without JavaScript and are
documented with examples in [`SHORTCODES.md`](SHORTCODES.md). The example
site shows every shortcode on the page
[/shortcodes/](https://example.org/shortcodes/).

