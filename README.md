# epub-xteink

Convert Markdown and PDF files into clean, reflowable EPUB books for the **XTEink X3** e-reader.

- **Markdown → EPUB 3** with Pandoc: table of contents, one file per chapter, footnotes, code, tables and images.
- **PDF → EPUB 3** with pdf2epub3: text, images, footnotes and an outline-based table of contents.
- **X3 styles** built in: one column, large serif text, hard borders and no colours, for the 3.7 inch monochrome screen (528 × 792 px).

## Run from the clone (no package install)

Python 3.10 or newer.

```sh
git clone https://github.com/mla133/epub-xteink.git
cd epub-xteink
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m epub_xteink examples/sample.md -o sample.epub
```

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\python` in place of `.venv/bin/...`.

Run the module from the clone folder, or set `PYTHONPATH` to that folder. The `requirements.txt` file installs the two libraries that do the conversion (Pandoc and pdf2epub3). You do not install this package itself.

For scanned PDF files, install the OCR extra instead:

```sh
.venv/bin/pip install -r requirements.txt "pdf2epub3[ocr]>=1.1"
```

## Install as a command

If you want the `epub-xteink` command on your PATH, install the package:

```sh
pip install "epub-xteink @ git+https://github.com/mla133/epub-xteink.git"
```

Pandoc comes bundled with the `pypandoc-binary` package. You do not need to install it yourself.

## Use

The examples use the `epub-xteink` command. From the clone, replace `epub-xteink` with `.venv/bin/python -m epub_xteink`.

```sh
epub-xteink book.md                       # writes book.epub next to book.md
epub-xteink book.md -o ~/Books/book.epub  # choose the output file
epub-xteink book.md --author "Jane Doe" --language en
epub-xteink paper.pdf                     # writes paper.epub next to paper.pdf
epub-xteink paper.pdf -o out/ --pages 1-40
```

`-o` accepts a file path or an existing folder. Copy the EPUB to the X3 microSD card, or send it with the XTEINK app.

### Options

| Option | Applies to | Meaning |
| --- | --- | --- |
| `-o, --output PATH` | both | Output EPUB file or folder. Default: next to the input file. |
| `--title TEXT` | both | Book title. Default for Markdown: `title` in front matter, then the file name. |
| `--author TEXT` | both | Author name. |
| `--language CODE` | both | Language code, for example `en`, `de` or `ja`. |
| `--css PATH` | both | Use your own stylesheet instead of the built-in X3 styles. |
| `--chapter-level N` | both | Heading level that starts a new chapter. Markdown default: `1`. PDF default: automatic (short chapters stay in one file; set `N` to split them). |
| `--toc-depth N` | Markdown | Number of heading levels in the table of contents. Default: `2`. |
| `--ocr auto\|force\|off` | PDF | OCR mode for scanned pages. Default: `auto`. |
| `--ocr-lang LANG` | PDF | OCR language. Default: `eng`. |
| `--pages RANGE` | PDF | Pages to convert, for example `1-40,55-`. Default: all pages. |

### Use it from Python

```python
from epub_xteink import convert_file

result = convert_file("book.md", "book.epub", title="My Book", author="Jane Doe")
print(result.output, result.warnings)
```

`convert_file()` takes the same options as the command line tool, as keyword arguments
(`css`, `chapter_level`, `toc_depth`, `ocr`, `ocr_lang`, `pages`).

## Notes for the X3

- The X3 reads EPUB and TXT. EPUB gives a much better result than PDF on the small screen.
- The built-in stylesheet avoids fixed page sizes, wide margins, colours and grey backgrounds. Text reflows to fit the screen.
- The X3 shows EPUB files in its own reader. Check your first book on the device, because readers can show some styles in different ways.
- Files with many tables, formulas or two-column pages need a look after the conversion. The X3 screen shows small tables and images at a small size.

## Limits

- PDF input is as good as the PDF. Text PDFs with headings and one column convert well. Scanned pages need the `[ocr]` extra.
- Markdown input uses Pandoc's Markdown: YAML front matter, tables, footnotes and fenced code blocks all work.

## Files

```
epub_xteink/
  __init__.py    public Python functions and version
  __main__.py    entry point for python -m epub_xteink
  cli.py         command line interface
  convert.py     Markdown and PDF conversion
  restyle.py     puts the X3 stylesheet into an EPUB
  xteink.css     reader styles for the X3 screen
examples/
  sample.md      small Markdown book
  sample.pdf     small PDF book
requirements.txt libraries needed to run from the clone
pyproject.toml   package data for pip install
```
