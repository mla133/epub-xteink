"""Convert one Markdown or PDF file into an EPUB for the XTEink X3."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .restyle import install_stylesheet

MARKDOWN_SUFFIXES = {".md", ".markdown", ".mdown", ".mkd"}
PDF_SUFFIXES = {".pdf"}

DEFAULT_CHAPTER_LEVEL = 1
DEFAULT_TOC_DEPTH = 2

_FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n(?:---|\.\.\.)\s*(?:\n|\Z)", re.S)


class ConversionError(Exception):
    """Raised when an input file cannot be converted."""


@dataclass
class ConversionResult:
    source: Path
    output: Path
    warnings: list[str] = field(default_factory=list)


def default_css() -> str:
    """Return the built-in XTEink X3 stylesheet."""
    return Path(__file__).with_name("xteink.css").read_text(encoding="utf-8")


def _resolve_output(source: Path, output: str | os.PathLike[str] | None) -> Path:
    if output is None:
        return source.with_suffix(".epub")
    candidate = Path(output)
    if candidate.is_dir():
        return candidate / (source.stem + ".epub")
    return candidate


def _title_from_name(source: Path) -> str:
    return re.sub(r"[-_]+ ", " ", source.stem).strip() or source.stem


def _front_matter(source: Path) -> str:
    # Front matter sits at the top of the file, so a short read is enough.
    with source.open("r", encoding="utf-8", errors="replace") as handle:
        head = handle.read(4096)
    match = _FRONT_MATTER_RE.match(head)
    return match.group(1) if match else ""


def _load_custom_css(css: str | os.PathLike[str] | None) -> Path | None:
    if css is None:
        return None
    path = Path(css).expanduser()
    if not path.is_file():
        raise ConversionError(f"Stylesheet not found: {path}")
    return path.resolve()


def _convert_markdown(
    source: Path,
    target: Path,
    *,
    title: str | None,
    author: str | None,
    language: str | None,
    css_path: Path,
    chapter_level: int,
    toc_depth: int,
) -> list[str]:
    try:
        import pypandoc
    except ImportError as exc:  # pragma: no cover - depends on the install
        raise ConversionError(
            "pypandoc is not installed. Install it with: pip install pypandoc-binary"
        ) from exc

    args = [
        "--toc",
        f"--toc-depth={toc_depth}",
        f"--split-level={chapter_level}",
        "--css",
        str(css_path),
    ]

    front_matter = _front_matter(source)
    has_title_in_file = bool(re.search(r"^title\s*:", front_matter, re.M))
    if title:
        args += ["--metadata", f"title={title}"]
    elif not has_title_in_file:
        args += ["--metadata", f"title={_title_from_name(source)}"]
    if author:
        args += ["--metadata", f"author={author}"]
    if language:
        args += ["--metadata", f"lang={language}"]

    try:
        pypandoc.convert_file(
            str(source.resolve()),
            to="epub3",
            format="markdown",
            outputfile=str(target),
            extra_args=args,
        )
    except RuntimeError as exc:
        raise ConversionError(f"Pandoc could not convert {source.name}: {exc}") from exc
    return []


def _convert_pdf(
    source: Path,
    target: Path,
    *,
    title: str | None,
    author: str | None,
    language: str | None,
    css: str,
    chapter_level: int | None,
    ocr: str,
    ocr_lang: str,
    pages: str | None,
) -> list[str]:
    try:
        from pdf2epub import ConversionOptions, convert as pdf_to_epub
    except ImportError as exc:  # pragma: no cover - depends on the install
        raise ConversionError(
            "pdf2epub3 is not installed. Install it with: pip install pdf2epub3"
        ) from exc

    options = ConversionOptions(
        title=title,
        author=author,
        language=language,
        pages=pages,
        ocr=ocr,
        ocr_lang=ocr_lang,
    )
    if chapter_level is not None:
        # The PDF converter merges short chapters into one file by default.
        # When the user picks a level, split at that level and keep the files.
        options.split_level = chapter_level
        options.min_chapter_chars = 0

    try:
        report = pdf_to_epub(str(source), str(target), options)
    except Exception as exc:
        message = str(exc).strip() or exc.__class__.__name__
        raise ConversionError(f"PDF conversion failed for {source.name}: {message}") from exc

    install_stylesheet(target, css)
    return [str(note) for note in (getattr(report, "warnings", None) or [])]


def convert_file(
    source: str | os.PathLike[str],
    output: str | os.PathLike[str] | None = None,
    *,
    title: str | None = None,
    author: str | None = None,
    language: str | None = None,
    css: str | os.PathLike[str] | None = None,
    chapter_level: int | None = None,
    toc_depth: int = DEFAULT_TOC_DEPTH,
    ocr: str = "auto",
    ocr_lang: str = "eng",
    pages: str | None = None,
) -> ConversionResult:
    """Convert ``source`` (Markdown or PDF) into an EPUB file.

    ``output`` can be a file path or an existing folder. By default the EPUB
    is written next to the source file with the same name and an ``.epub``
    suffix. ``css`` replaces the built-in XTEink stylesheet.
    """
    source = Path(source).expanduser()
    if not source.is_file():
        raise ConversionError(f"Input file not found: {source}")

    suffix = source.suffix.lower()
    target = _resolve_output(source, output)
    if target.suffix.lower() != ".epub":
        target = target.with_suffix(target.suffix + ".epub") if target.suffix else target.with_suffix(".epub")

    custom_css = _load_custom_css(css)
    target.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="epub-xteink-") as work_dir:
        work_target = Path(work_dir) / "book.epub"

        if suffix in MARKDOWN_SUFFIXES:
            warnings = _convert_markdown(
                source,
                work_target,
                title=title,
                author=author,
                language=language,
                css_path=custom_css or Path(__file__).with_name("xteink.css"),
                chapter_level=chapter_level if chapter_level is not None else DEFAULT_CHAPTER_LEVEL,
                toc_depth=toc_depth,
            )
        elif suffix in PDF_SUFFIXES:
            warnings = _convert_pdf(
                source,
                work_target,
                title=title,
                author=author,
                language=language,
                css=custom_css.read_text(encoding="utf-8") if custom_css else default_css(),
                chapter_level=chapter_level,
                ocr=ocr,
                ocr_lang=ocr_lang,
                pages=pages,
            )
        else:
            raise ConversionError(
                f"Unsupported file type '{source.suffix or source.name}'. "
                "Use a Markdown file (.md) or a PDF (.pdf)."
            )

        shutil.move(str(work_target), target)

    return ConversionResult(source=source, output=target, warnings=warnings)
