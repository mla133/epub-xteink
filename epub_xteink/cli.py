"""Command line interface for epub-xteink."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .convert import ConversionError, convert_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="epub-xteink",
        description=(
            "Convert a Markdown or PDF file into a reflowable EPUB for the XTEink X3 e-reader."
        ),
    )
    parser.add_argument("input", type=Path, help="Markdown (.md) or PDF file to convert")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output EPUB file, or an existing folder (default: next to the input file)",
    )
    parser.add_argument("--title", help="Book title (default: front matter, or the file name)")
    parser.add_argument("--author", help="Author name")
    parser.add_argument("--language", help="Language code, for example en, de or ja")
    parser.add_argument(
        "--css",
        type=Path,
        help="Use your own stylesheet instead of the built-in XTEink styles",
    )
    parser.add_argument(
        "--chapter-level",
        type=int,
        metavar="N",
        help=(
            "Heading level that starts a new chapter. "
            "Markdown default: 1. PDF default: automatic."
        ),
    )
    parser.add_argument(
        "--toc-depth",
        type=int,
        default=2,
        metavar="N",
        help="Number of heading levels in the table of contents for Markdown (default: 2)",
    )
    parser.add_argument(
        "--ocr",
        choices=("auto", "force", "off"),
        default="auto",
        help=(
            "OCR mode for PDF files (default: auto). "
            "OCR for scanned pages needs: pip install 'epub-xteink[ocr]'"
        ),
    )
    parser.add_argument(
        "--ocr-lang",
        default="eng",
        metavar="LANG",
        help="OCR language for PDF files (default: eng)",
    )
    parser.add_argument(
        "--pages",
        metavar="RANGE",
        help="PDF pages to convert, for example 1-40,55- (default: all pages)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = convert_file(
            args.input,
            args.output,
            title=args.title,
            author=args.author,
            language=args.language,
            css=args.css,
            chapter_level=args.chapter_level,
            toc_depth=args.toc_depth,
            ocr=args.ocr,
            ocr_lang=args.ocr_lang,
            pages=args.pages,
        )
    except ConversionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for note in result.warnings:
        print(f"note: {note}", file=sys.stderr)

    size_kb = result.output.stat().st_size / 1024
    print(f"Wrote {result.output} ({size_kb:.0f} KB)")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
