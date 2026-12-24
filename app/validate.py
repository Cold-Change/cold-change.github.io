"""Check content parity and local link targets before a build can be published."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup

from content import ADVANCED_MATH_CORRECTION, CHAPTER_5_HOMEWORK, DOCS, LEGACY_HOSTS, rewrite_links


def digest(path):
    with path.open("rb") as stream:
        return sha256(stream.read()).digest()


def validate(out, sources, keep, as_document):
    errors = []
    for source in sources:
        if not keep(source):
            continue
        target = out / source
        if not target.is_file():
            errors.append(f"Missing preserved resource {source}")
        elif not as_document(source) and digest(DOCS / source) != digest(target):
            errors.append(f"File changed unexpectedly: {source}")
        elif as_document(source):
            before = BeautifulSoup((DOCS / source).read_text(encoding="utf-8"), "html.parser").find("main")
            after = BeautifulSoup(target.read_text(encoding="utf-8"), "html.parser").find("main")
            rewrite_links(before, source)
            if source == CHAPTER_5_HOMEWORK:
                correction = after.select_one('[id="exercise-5.16"] details > [data-course-correction="exercise-5.16"]')
                if correction is None or correction.get_text() != ADVANCED_MATH_CORRECTION:
                    errors.append("Missing or incorrect course note for Exercise 5.16")
                if correction:
                    correction.decompose()
            if before.decode_contents() != after.decode_contents():
                errors.append(f"Quarto document content changed unexpectedly: {source}")

    @lru_cache(maxsize=None)
    def anchors(path):
        return {tag.get("id") for tag in BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser").select("[id]")}

    public_files = {file.relative_to(out).as_posix() for file in out.rglob("*") if file.is_file()}
    count = 0
    for file in sorted(out.rglob("*.html")):
        name = file.relative_to(out).as_posix()
        if name.startswith("site_libs/") or any(part.endswith("_files") for part in Path(name).parts):
            continue
        soup = BeautifulSoup(file.read_text(encoding="utf-8"), "html.parser")
        for tag in soup.select("[href], [src], [data-src], [poster]"):
            for attr in ("href", "src", "data-src", "poster"):
                value = tag.get(attr, "").strip()
                if not value:
                    continue
                uri = urlsplit(urljoin("https://stat117.invalid/" + name, value))
                if uri.hostname in LEGACY_HOSTS:
                    errors.append(f"{name}: link to former site {value}")
                    continue
                if uri.hostname != "stat117.invalid":
                    continue
                target_name = unquote(uri.path.lstrip("/"))
                if target_name not in public_files:
                    target_name = (target_name.rstrip("/") + "/index.html").lstrip("/")
                target = out / target_name
                if target_name not in public_files:
                    errors.append(f"{name}: missing {value}")
                elif uri.fragment and target.suffix == ".html" and tag.name == "a":
                    anchor = unquote(uri.fragment.removeprefix("/"))
                    if anchor and not anchor.isdecimal() and anchor not in anchors(target):
                        errors.append(f"{name}: missing anchor {value}")
                count += 1
    if (out / "internal").exists() or (out / "docs" / "internal").exists():
        errors.append("Internal proposal files are in the publication artifact")
    if errors:
        raise ValueError("\n".join(errors))
    return count
