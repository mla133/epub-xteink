---
title: The Pocket Reader
author: Example Author
language: en
---

# The Small Screen

A pocket reader must fit in one hand. Its screen is small, so text must be
large and calm. This book shows how a Markdown file becomes an EPUB for the
XTEink X3.

## Why simple styles win

E Ink shows black and white. There is no colour to carry meaning, so the
layout must do the work:

- one column of text,
- clear headings,
- short paragraphs,
- no wide tables.

> A good book page does not ask the reader to work.

# Lists and Code

Numbered steps are easy to follow on a small screen:

1. Write your text in Markdown.
2. Convert it with `epub-xteink book.md`.
3. Copy the EPUB to the reader.

A short code block stays readable when it wraps:

```python
from epub_xteink import convert_file

convert_file("book.md", chapter_level=1)
```

# Tables and Notes

Tables use small print and hard borders[^1].

| Format | Reader support | Result on the X3 |
| --- | --- | --- |
| Markdown | good | very good |
| PDF | good | depends on the PDF |

[^1]: On E Ink, a solid border is clearer than a grey fill.
