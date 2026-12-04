+++
title = "Shortcodes"
date = 2026-06-01T00:00:00Z
description = "The shortcodes of the theme: boxes, pictures, definitions, dates and links."
layout = "page"
+++

The theme comes with shortcodes for the elements that keep coming back in
articles of an information site: boxes, pictures with a caption, definitions,
dates and links. This page shows every shortcode of the theme. The full
documentation is in `SHORTCODES.md` in the repository of the theme.

## The summary box

A summary repeats the most important information of an article in two or
three sentences. It is placed at the top of the article.

{{< summary title="In short" >}}
The council collects feedback on the new noise rules until 15 June 2026.
The public meeting takes place on 12 June 2026 at the community centre.
{{< /summary >}}

```text
{{</* summary title="In short" */>}}
The council collects feedback until 15 June 2026.
{{</* /summary */>}}
```

## Boxes for notes, tips, warnings and important information

A callout marks a passage that needs attention. The type of the box is
written as text, so the meaning does not depend on the colour.

{{< callout type="note" >}}
The feedback form is also available at the community centre, in paper form.
{{< /callout >}}

{{< callout type="tip" title="Before you come" >}}
Bring the letter from the city council. It has the number of your case.
{{< /callout >}}

{{< callout type="warning" title="Deadline" >}}
The comments have to be sent **before 15 June 2026**. Later comments are
not read.
{{< /callout >}}

{{< callout type="important" >}}
The new rules apply to every building site in the district, also to small
renovations.
{{< /callout >}}

```text
{{</* callout type="warning" title="Deadline" */>}}
The comments have to be sent **before 15 June 2026**.
{{</* /callout */>}}
```

## Pictures with a caption

A figure places a picture inside the text. The alternative text describes
the picture; an empty alternative text marks a decorative picture.

{{< figure src="images/noise-ordinance.svg"
           alt="Illustration of a siren"
           caption="The new noise rules apply from 1 July 2026."
           credit="Illustration: Plural Activism" >}}

```text
{{</* figure src="images/noise-ordinance.svg"
           alt="Illustration of a siren"
           caption="The new noise rules apply from 1 July 2026."
           credit="Illustration: Plural Activism" */>}}
```

## Definitions of words

A term explains a word at the place where it is used. It is useful in easy
language and in articles for people who are new to a topic.

The city wants to change the {{< term "quiet hours" "the period between 10 pm and 6 am" >}}.

If a page lists the same word in its glossary, the word links to that entry.

```text
{{</* term "quiet hours" "the period between 10 pm and 6 am" */>}}
```

## Dates, times and places

An event box holds the date, the time and the place of an event. The date is
written in a `time` element, so that a calendar or a screen reader can use
it.

{{< event date="2026-06-12"
         time="18:00 – 20:00"
         location="Community centre, Elm Street 4"
         title="Public meeting on the noise rules"
         link="https://example.org/noise-meeting"
         linkText="Agenda and registration" >}}

```text
{{</* event date="2026-06-12"
         time="18:00 – 20:00"
         location="Community centre, Elm Street 4" */>}}
```

## Prominent links

A button marks a link that the reader should not miss, for example a form
or a download.

{{< button href="https://example.org/noise-feedback" >}}
Give your feedback
{{< /button >}}

```text
{{</* button href="https://example.org/noise-feedback" */>}}
Give your feedback
{{</* /button */>}}
```

## Tables with a caption

A table lists values that belong together, for example opening hours. The
shortcode adds the caption and the scope of the column headers – both are
missing in a Markdown table.

{{< table caption="Opening hours of the community centre" >}}
| Day | Morning | Afternoon |
| --- | --- | --- |
| Monday | closed | 14:00 – 18:00 |
| Tuesday | 9:00 – 12:00 | 14:00 – 18:00 |
| Wednesday | 9:00 – 12:00 | closed |
{{< /table >}}

```text
{{</* table caption="Opening hours of the community centre" */>}}
| Day | Morning | Afternoon |
| --- | --- | --- |
| Monday | closed | 14:00 – 18:00 |
{{</* /table */>}}
```
