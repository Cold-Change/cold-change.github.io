"""Build and validate the deployable STAT 117 static catalog."""

import argparse
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from pypdf import PdfReader

from content import (
    ADVANCED_MATH_CORRECTION, APP, CHAPTER_5_HOMEWORK, COURSE, COURSE_INDEX, DOCS, FILES, NAVIGATION, ROOT, SYLLABUS,
    read_catalog, read_syllabus, rewrite_links, soup_for,
)
from validate import validate


OUTPUT_ROOT = ROOT / "_site"
OUTPUT = OUTPUT_ROOT / "stat117"
DEFAULT_PUBLIC_URL = "https://cold-change.github.io"
APP_SCRIPTS = ("/assets/appearance.js", "/assets/course.js")
TEMPLATES = Environment(loader=FileSystemLoader(APP / "templates"), autoescape=select_autoescape(),
                        undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def tracked_documents():
    names = subprocess.check_output(["git", "ls-files", "-z", "--", "docs"], cwd=ROOT).decode("utf-8")
    return [name.removeprefix("docs/") for name in names.split("\0") if name]


def keep_original(path):
    return path == "styles.css" or path.startswith(("dataset/", "topics/", "site_libs/", f"{FILES}/", f"{COURSE}/data/")) \
        or path.startswith(f"{COURSE}/") and "/" not in path.removeprefix(f"{COURSE}/") and path.endswith(".css")


def course_document(path):
    return path.endswith(".html") and not path.startswith("site_libs/") and not any(
        part.endswith("_files") for part in path.split("/")
    ) and not path.lower().endswith("_slide.html")


def write(out, path, content):
    dest = out / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8", newline="\n")


def render(out, path, template, context, **variables):
    write(out, path, TEMPLATES.get_template(template).render(**(context | variables)))


def rehost_document(path, context):
    source = soup_for(path)
    main = source.find("main")
    if main is None:
        raise ValueError(f"Quarto content missing in {path}")
    rewrite_links(main, path)
    if path == CHAPTER_5_HOMEWORK:
        solution = main.select_one('[id="exercise-5.16"] details')
        if solution is None:
            raise ValueError("Exercise 5.16 solution is missing from Chapter 5 homework")
        correction = source.new_tag("p", attrs={"class": "notice", "data-course-correction": "exercise-5.16"})
        correction.string = ADVANCED_MATH_CORRECTION
        solution.append(correction)
    for node in source.select(
        "#quarto-header, #quarto-sidebar, #quarto-search-results, .quarto-secondary-nav, "
        "nav.page-navigation, footer.footer, #quarto-search-options, [src*='site_libs/quarto-search/'], "
        "[src*='site_libs/quarto-nav/']"
    ):
        if node.parent:
            node.decompose()
    main["tabindex"] = "-1"
    source.html["data-theme"] = "default"
    source.body["class"] = ["quarto-reader"]
    header = TEMPLATES.get_template("header.html").render(**(context | {"selected": "Resources", "page_url": "/" + path}))
    header = header.replace('href="#main-content"', f'href="#{main.get("id", "quarto-document-content")}"', 1)
    content = source.select_one("#quarto-content")
    (content or main).insert_before(BeautifulSoup(header, "html.parser"))
    appearance = source.new_tag("script", src=APP_SCRIPTS[0])
    source.head.insert(0, appearance)
    source.head.append(source.new_tag("link", rel="stylesheet", href="/assets/course.css"))
    return str(source)


def print_syllabus(out, context, executable=None):
    from playwright.sync_api import sync_playwright

    html_print = TEMPLATES.get_template("print.html").render(**context)
    path = out / context["syllabus_pdf"].lstrip("/")
    path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        args = {"executable_path": executable} if executable else {}
        browser = playwright.chromium.launch(**args)
        page = browser.new_page()
        page.set_content(html_print, wait_until="load")
        page.pdf(path=path, prefer_css_page_size=True, tagged=True, outline=True)
        browser.close()
    reader = PdfReader(path)
    text = " ".join(" ".join(page.extract_text() for page in reader.pages).split())
    missing_dates = [row["date"] for row in context["schedule"] if row["date"] not in text]
    if missing_dates or "Tentative course schedule" not in text:
        raise ValueError(f"Syllabus PDF is missing schedule text for {missing_dates}")
    for page in reader.pages:
        for reference in page.get("/Annots", []):
            action = reference.get_object().get("/A", {})
            uri = str(action.get("/URI", ""))
            if "/weeks/" in uri or "lu08.github.io" in uri:
                raise ValueError(f"Stale syllabus PDF destination: {uri}")
    return len(reader.pages)


def assemble(out, public_url, executable):
    catalog = read_catalog()
    context = read_syllabus() | {"navigation": NAVIGATION, "public_url": public_url}
    originals = tracked_documents()
    counts = Counter()
    for path in originals:
        if not keep_original(path):
            continue
        if course_document(path):
            write(out, path, rehost_document(path, context))
            counts["quarto_documents"] += 1
        else:
            destination = out / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(DOCS / path, destination)
            counts["verbatim_files"] += 1

    shutil.copytree(APP / "static", out / "assets")
    write(out, ".nojekyll", "")
    render(out, "index.html", "catalog.html", context, title="Introduction to Statistics", selected="Chapters",
           page_url="/", chapters=catalog["chapters"], description=catalog["description"],
           search_index=catalog["chapter_search"], search_label="Find a chapter", search_placeholder="Search chapters",
           result_count=f'{len(catalog["chapters"])} chapters')
    for chapter in catalog["chapters"]:
        render(out, f'chapters/{chapter["number"]}/index.html', "chapter.html", context, title=chapter["title"],
               selected="Chapters", page_url=chapter["url"], chapter=chapter)
        render(out, chapter["url"].strip("/") + "/slides/index.html", "slides.html", context,
               title=f'Chapter {chapter["number"]} slides', chapter=chapter)
    render(out, "schedule/index.html", "schedule.html", context, title="Course schedule", selected="Schedule", page_url="/schedule/")
    render(out, "syllabus/index.html", "syllabus.html", context, title="Syllabus", selected="Syllabus", page_url="/syllabus/")
    render(out, "resources/index.html", "resources.html", context, title="Resources", selected="Resources",
           page_url="/resources/", groups=catalog["groups"], search_index=catalog["resource_search"],
           search_label="Find a resource", search_placeholder="Search resources",
           result_count=f'{len(catalog["resource_search"])} resources')
    for key, reference in catalog["references"].items():
        route = f"/resources/{key}/"
        render(out, route.strip("/") + "/index.html", "reference.html", context, title=reference["title"],
               selected="Resources", page_url=route, reference=reference)

    aliases = [(COURSE_INDEX, "STAT 117 chapters", "/"), (SYLLABUS, "the syllabus", "/syllabus/")]
    aliases.extend((path, "the Spring course schedule", "/schedule/") for path in originals
                   if re.fullmatch(f"{COURSE}/weeks/.*\\.html", path) and "_files/" not in path)
    for path, title, destination in aliases:
        render(out, path, "redirect.html", context, title=title, destination=destination)
    write(out, "404.html", '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
         'content="width=device-width, initial-scale=1"><title>Page unavailable · STAT 117</title>'
         '<link rel="stylesheet" href="/assets/course.css"><main class="main"><h1>Page unavailable</h1>'
         '<p><a href="/">Open the STAT 117 chapter catalog</a></p></main></html>')
    counts["pdf_pages"] = print_syllabus(out, context, executable)
    counts["chapters"] = len(catalog["chapters"])
    counts["practice_questions"] = sum(len(items) for c in catalog["chapters"] for items in c["questions"].values())
    counts["schedule_rows"] = len(context["schedule"])
    counts["local_references"] = validate(out, originals, keep_original, course_document)
    return counts


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-url", default=DEFAULT_PUBLIC_URL, help="Canonical app address for links in the syllabus PDF.")
    parser.add_argument("--chromium", help="Optional local Chromium browser executable.")
    args = parser.parse_args()
    parts = urlsplit(args.public_url.rstrip("/"))
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.path or parts.query or parts.fragment or parts.username:
        parser.error("--public-url must be an HTTP(S) origin, without credentials or a path")
    args.public_url = args.public_url.rstrip("/")
    return args


if __name__ == "__main__":
    args = parse_args()
    if OUTPUT_ROOT.resolve() != OUTPUT_ROOT or OUTPUT.resolve() != OUTPUT:
        raise SystemExit("The build directory must be inside this checkout at _site/stat117")
    OUTPUT_ROOT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT_ROOT, prefix="stat117-build-") as work:
        staging = Path(work) / "site"
        staging.mkdir()
        counts = assemble(staging, args.public_url, args.chromium)
        if OUTPUT.exists():
            shutil.rmtree(OUTPUT)
        staging.rename(OUTPUT)
    print(json.dumps(dict(counts) | {"output": str(OUTPUT)}, indent=2))
