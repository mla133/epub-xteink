"""Install the XTEink reader stylesheet into an EPUB file that already exists."""

from __future__ import annotations

import os
import posixpath
import re
import shutil
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote

_CONTAINER_NS = "urn:oasis:names:tc:opendocument:xmlns:container"
_OPF_NS = "http://www.idpf.org/2007/opf"
_HTML_TYPES = {"application/xhtml+xml", "text/html"}

_LINK_TAG_RE = re.compile(rb"<link\b[^>]*>", re.I)
_HREF_RE = re.compile(rb"""\bhref\s*=\s*["']([^"']+)["']""", re.I)
_REL_RE = re.compile(rb"""\brel\s*=\s*["']([^"']+)["']""", re.I)
_HEAD_END_RE = re.compile(rb"</head\s*>", re.I)
_MANIFEST_END_RE = re.compile(rb"</manifest\s*>", re.I)


def _join(base_dir: str, href: str) -> str:
    """Resolve an EPUB href (a URL) to a path inside the zip."""
    path = unquote(href.split("#", 1)[0].split("?", 1)[0])
    return posixpath.normpath(posixpath.join(base_dir, path))


def _is_remote(href: str) -> bool:
    return "://" in href or href.startswith("//") or href.startswith("data:")


def _find_opf(zf: zipfile.ZipFile) -> str:
    try:
        container = zf.read("META-INF/container.xml")
    except KeyError as exc:
        raise ValueError("Not a valid EPUB: META-INF/container.xml is missing") from exc
    root = ET.fromstring(container)
    for rootfile in root.iter(f"{{{_CONTAINER_NS}}}rootfile"):
        full_path = rootfile.get("full-path")
        if full_path:
            return full_path
    raise ValueError("Not a valid EPUB: container.xml has no rootfile")


def _read_manifest(opf_data: bytes, opf_dir: str) -> tuple[list[str], set[str]]:
    """Return the content documents and the CSS files listed in the OPF manifest."""
    root = ET.fromstring(opf_data)
    documents: list[str] = []
    stylesheets: set[str] = set()
    for item in root.iter(f"{{{_OPF_NS}}}item"):
        href = item.get("href")
        if not href:
            continue
        media_type = (item.get("media-type") or "").lower()
        path = _join(opf_dir, href)
        if media_type in _HTML_TYPES:
            documents.append(path)
        elif media_type == "text/css":
            stylesheets.add(path)
    return documents, stylesheets


def _stylesheet_links(data: bytes, doc_dir: str, known_css: set[str]) -> list[str]:
    """Return the local CSS files that one content document links to."""
    found: list[str] = []
    for tag in _LINK_TAG_RE.findall(data):
        href_match = _HREF_RE.search(tag)
        if not href_match:
            continue
        href = href_match.group(1).decode("utf-8", "replace")
        rel_match = _REL_RE.search(tag)
        rel = rel_match.group(1).decode("utf-8", "replace").lower() if rel_match else ""
        if "stylesheet" not in rel and not href.lower().split("#", 1)[0].endswith(".css"):
            continue
        if _is_remote(href):
            continue
        path = _join(doc_dir, href)
        if path in known_css:
            found.append(path)
    return found


def _add_link(data: bytes, href: str) -> bytes | None:
    """Insert a stylesheet link at the end of <head>. Return None if there is no <head>."""
    tag = f'<link rel="stylesheet" type="text/css" href="{href}"/>'.encode("utf-8")
    match = _HEAD_END_RE.search(data)
    if match is None:
        return None
    return data[: match.start()] + tag + data[match.start():]


def install_stylesheet(epub_path: str | os.PathLike[str], css: str) -> list[str]:
    """Use ``css`` as the only reader stylesheet of the EPUB at ``epub_path``.

    If the EPUB already links local stylesheets, their content is replaced.
    If it has none, a new ``xteink.css`` is added, listed in the OPF manifest,
    and linked from every content document.

    Return a short list of what changed.
    """
    epub_path = Path(epub_path)
    css_bytes = css.encode("utf-8")

    with zipfile.ZipFile(epub_path) as zf:
        infos = zf.infolist()
        names = {info.filename for info in infos}
        opf_path = _find_opf(zf)
        opf_dir = posixpath.dirname(opf_path)
        opf_data = zf.read(opf_path)

        documents, known_css = _read_manifest(opf_data, opf_dir)
        known_css = {path for path in known_css if path in names or path.endswith(".css")}
        documents = [path for path in documents if path in names]

        linked: list[str] = []
        doc_links: dict[str, list[str]] = {}
        for doc in documents:
            data = zf.read(doc)
            links = _stylesheet_links(data, posixpath.dirname(doc), known_css)
            doc_links[doc] = links
            for link in links:
                if link not in linked:
                    linked.append(link)

        actions: list[str] = []
        new_files: dict[str, bytes] = {}
        replaced: set[str] = set()
        new_opf: bytes | None = None

        if linked:
            # Replace every stylesheet the book already uses, so none can
            # load after ours and override it.
            for path in linked:
                replaced.add(path)
                actions.append(f"replaced existing stylesheet {path}")
            link_target = linked[0]
        else:
            # No stylesheet at all: add one next to the OPF file.
            stem, number = "xteink", 1
            css_path = posixpath.join(opf_dir, "xteink.css")
            while css_path in names:
                number += 1
                css_path = posixpath.join(opf_dir, f"{stem}-{number}.css")
            new_files[css_path] = css_bytes
            actions.append(f"added stylesheet {css_path}")
            link_target = css_path

            item_id = "xteink-css"
            while f'id="{item_id}"'.encode("utf-8") in opf_data:
                item_id += "-2"
            href = posixpath.relpath(css_path, opf_dir) if opf_dir else css_path
            item = f'<item id="{item_id}" href="{href}" media-type="text/css"/>'.encode("utf-8")
            match = _MANIFEST_END_RE.search(opf_data)
            if match is None:
                raise ValueError("Not a valid EPUB: the OPF manifest is missing")
            new_opf = opf_data[: match.start()] + item + opf_data[match.start():]

        # Make sure every content document links to the stylesheet.
        changed_docs: dict[str, bytes] = {}
        for doc in documents:
            if link_target in doc_links[doc]:
                continue
            href = posixpath.relpath(link_target, posixpath.dirname(doc) or ".")
            updated = _add_link(zf.read(doc), href)
            if updated is not None:
                changed_docs[doc] = updated
                actions.append(f"linked stylesheet in {doc}")

        # Rewrite the archive. Keep "mimetype" first and uncompressed.
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=epub_path.parent, prefix=".epub-xteink-", suffix=".epub", delete=False
            ) as tmp:
                tmp_path = Path(tmp.name)

            with zipfile.ZipFile(tmp_path, "w") as zout:
                for info in infos:
                    out_info = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                    out_info.external_attr = info.external_attr
                    out_info.compress_type = (
                        zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED
                    )

                    if info.is_dir():
                        zout.writestr(out_info, b"")
                    elif info.filename in replaced or info.filename in new_files:
                        zout.writestr(out_info, css_bytes)
                    elif info.filename in changed_docs:
                        zout.writestr(out_info, changed_docs[info.filename])
                    elif info.filename == opf_path and new_opf is not None:
                        zout.writestr(out_info, new_opf)
                    else:
                        with zf.open(info) as source, zout.open(out_info, "w") as target:
                            shutil.copyfileobj(source, target)

                for path, data in new_files.items():
                    if path not in names:
                        zout.writestr(path, data, compress_type=zipfile.ZIP_DEFLATED)
        except BaseException:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
            raise

    os.replace(tmp_path, epub_path)
    return actions
