+++
title = "Accessibility Statement"
date = 2026-01-02T00:00:00Z
description = "How the Plural Newspaper example site supports accessible reading."
layout = "page"
+++

This example site is built with the **Plural Newspaper** Hugo theme. The theme
targets **WCAG 2.1 Level AA** and works completely without JavaScript.

## What the theme does

- A skip link is the first key press on every page; it jumps to the main content.
- All interactive elements are native links and buttons, so they work with the keyboard.
- The focus is always visible, in all three colour schemes (light, dark, high contrast).
- Every image has alternative text, decorative images are marked as such.
- The colour schemes honour `prefers-color-scheme` and `prefers-contrast`.
- Motion is reduced when the system asks for it (`prefers-reduced-motion`).

## Known limitations

- The interface language (labels such as “Share this post”) is English in every
  language version. The content itself is translated.
- The masonry layout of the post lists arranges the articles in columns. The
  visual order is therefore different from the reading order.

## Feedback

If you find a barrier on this site, please report it to the address in the
footer. We aim to answer within five working days.

The detailed documentation of the accessibility baseline, the test matrix and
the known limitations of the theme is part of the theme repository
(`ACCESSIBILITY.md`).
