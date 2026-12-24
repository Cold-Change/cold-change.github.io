"""Read the published Quarto course and its syllabus without re-rendering it."""

import json
import posixpath
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from bs4 import BeautifulSoup
from markupsafe import Markup


APP = Path(__file__).resolve().parent
ROOT = APP.parent
DOCS = ROOT / "docs"
COURSE = "teaching/STAT117"
FILES = f"{COURSE}/course_documents"
COURSE_INDEX = f"{COURSE}/index.html"
DOCUMENTS_INDEX = f"{FILES}/index.html"
DATA_INDEX = f"{COURSE}/data/index.html"
CHAPTER_5_HOMEWORK = f"{FILES}/homework/chapter_5.html"
ADVANCED_MATH_CORRECTION = "Correction for Exercise 5.16. The overall proportion is 226 ÷ 491, or about 46.0%."
SYLLABUS = f"{COURSE}/syllabus.html"
ARCHIVE_URL = "https://github.com/Cold-Change/cold-change.github.io/tree/archive-12-23"
LEGACY_HOSTS = {"cold-change.github.io", "lu08.github.io"}
NAVIGATION = {"Chapters": "/", "Schedule": "/schedule/", "Syllabus": "/syllabus/", "Resources": "/resources/"}

CHAPTERS = {
    1: ("Introduction", "Data structure, variables, and levels of measurement."),
    2: ("Examining univariate distributions", "Describe and compare distributions for one variable."),
    3: ("Locations, spread, and skewness", "Summarize a distribution’s center, variability, and shape."),
    4: ("Transformations and z-scores", "See how rescaling or shifting changes a variable, then compare relative positions."),
    5: ("Bivariate relationships", "Choose methods for two variables, from scatterplots to contingency tables."),
    6: ("Simple linear regression", "Use linear models to predict and interpret an outcome."),
    7: ("Basic discrete probability", "Reason about events and combine their probabilities."),
    8: ("Normal distribution", "Find and interpret areas under the normal curve."),
    9: ("Central limit theorem", "Compare a population distribution with the distribution of a sample mean."),
    11: ("Inferences involving the mean", "Choose among one-sample, paired, and independent-sample procedures."),
    13: ("Analysis of variance (ANOVA)", "Compare group means and interpret an ANOVA result."),
}


def path_url(path):
    return "/" + quote(path.lstrip("/"), safe="/")


def local_url(href, page):
    """Return the site-relative destination of a link, or None for an external link."""
    parts = urlsplit(href)
    if parts.netloc and parts.hostname not in LEGACY_HOSTS or parts.scheme not in {"", "http", "https"}:
        return None
    if parts.netloc and not parts.path:
        return "/"
    path = unquote(parts.path)
    if not path:
        return "/" + page
    base = "/" + posixpath.dirname(page)
    result = posixpath.normpath(posixpath.join(base, path))
    return result + ("/" if path.endswith("/") and result != "/" else "")


def app_link(href, page):
    parts = urlsplit(href)
    if not parts.path and not parts.netloc:
        return href
    destination = local_url(href, page)
    if destination is None:
        return href
    if destination in {"/", "/index.html", "/teaching/", "/teaching/index.html", "/cv/", "/cv/index.html",
                       f"/{COURSE}/", f"/{COURSE_INDEX}"}:
        destination = "/"
    elif destination == f"/{SYLLABUS}":
        destination = "/syllabus/"
    elif destination.startswith(f"/{COURSE}/weeks"):
        return "/schedule/"
    elif destination.endswith(".qmd"):
        destination = destination.removesuffix(".qmd") + ".html"
    return urlunsplit(("", "", quote(destination, safe="/"), parts.query, parts.fragment))


def soup_for(path):
    return BeautifulSoup((DOCS / path).read_text(encoding="utf-8"), "html.parser")


def rewrite_links(soup, page):
    for link in soup.select("a[href]"):
        original = link["href"]
        url = app_link(original, page)
        text = link.get_text(strip=True)
        if url == "/schedule/" and text.lower() == "weekly modules":
            link.string = "course schedule"
        elif url != original and urlsplit(original).hostname in LEGACY_HOSTS and text == original:
            link.string = "Course schedule" if url == "/schedule/" else "STAT 117 course catalog"
        link["href"] = url
        parts = urlsplit(url)
        if parts.hostname and (link.get("target") == "_blank" or parts.hostname in LEGACY_HOSTS):
            link["rel"] = ["noopener"]


def number_list(text):
    references = re.findall(r"\b(?:Chs?\.|Chapters?)\s*(\d+(?:\s*(?:[–-]\s*|,\s*(?:and\s+)?|\s+and\s+)\d+)*)", text)
    found = set()
    for reference in references:
        for piece in re.split(r",\s*(?:and\s+)?|\s+and\s+", reference):
            limits = [int(value) for value in re.findall(r"\d+", piece)]
            found.update(range(limits[0], limits[-1] + 1))
    return sorted(found.intersection(CHAPTERS))


def read_syllabus():
    source = (ROOT / COURSE / "syllabus.qmd").read_text(encoding="utf-8")
    term = re.search(r"\bSpring \d{4}\b", source).group()
    year = term.split()[-1]
    schedule = []
    for line in source.splitlines():
        if not re.match(r"^\|\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),", line):
            continue
        day, topic, assessment = (cell.strip() for cell in line.strip("|").split("|"))
        assessment = assessment.replace("**", "")
        iso = datetime.strptime(f"{day.split(', ', 1)[1]} {year}", "%b %d %Y").date().isoformat()
        schedule.append({"date": day, "iso": iso, "topic": topic, "assessment": assessment,
                         "chapters": number_list(f"{topic} {assessment}")})
    if not schedule:
        raise ValueError("No dated rows in the Spring syllabus schedule")
    final = re.search(r"^\*\*Optional final exam\.\*\*[ \t]+(.+)$", source, re.M)
    syllabus = soup_for(SYLLABUS)
    main = syllabus.find("main")
    materials = main.find("a", string="weekly modules")
    if materials:
        following = materials.next_sibling
        before, match, after = str(following).partition(" for course materials and this syllabus for Spring dates.")
        if match:
            materials["href"] = "/"
            materials.string = "chapter catalog"
            dates = syllabus.new_tag("a", href="/schedule/")
            dates.string = "course schedule"
            following.replace_with(before + " for course materials and ", dates, " for dates." + after)
    rewrite_links(main, SYLLABUS)
    calendar_notes = ""
    for child in main.find_all(recursive=False):
        text = child.get_text(" ", strip=True)
        if text.startswith("Drew calendar dates."):
            calendar_notes = str(child)
            child.decompose()
        elif child.name in {"header", "table"} or text.startswith(("Download the Spring", "Optional final exam (estimated).", "Optional final exam.")):
            child.decompose()
    pdfs = list((DOCS / COURSE).glob(f"SP{year}*_syllabus.pdf"))
    if len(pdfs) != 1:
        raise ValueError(f"Expected one {term} syllabus PDF")
    return {"term": term, "schedule": schedule, "final": final.group(1) if final else "",
            "syllabus": Markup(main.decode_contents()), "calendar_notes": Markup(calendar_notes),
            "syllabus_pdf": path_url(pdfs[0].relative_to(DOCS).as_posix())}


def resource(title, url, *, pdf=None, words=""):
    return {"title": title, "url": url, "download": urlsplit(url).path.lower().endswith((".pdf", ".csv", ".sav")),
            "pdf": pdf, "words": words}


def text_for_search(soup):
    content = soup.find("main") or soup.select_one(".slides") or soup.body
    if not content:
        return ""
    return " ".join(text.strip() for text in content.stripped_strings if text.strip())


def search_row(title, url, words="", download=False, *, note=None):
    tokens = re.findall(r"[\w'-]{3,}", words.lower())
    row = [title, url, " ".join(dict.fromkeys(tokens[:220]))[:950], download]
    if note:
        row.append(note)
    return row


def read_questions():
    chapters = defaultdict(lambda: defaultdict(list))
    items = json.loads((APP / "questions.json").read_text(encoding="utf-8"))
    for entry in items:
        chapter = entry["chapter"]
        if chapter not in CHAPTERS:
            raise ValueError(f"Unexpected practice chapter {chapter}")
        if not all(entry.get(field) for field in ("group", "prompt", "hint", "solution")):
            raise ValueError(f"Incomplete practice item in chapter {chapter}")
        evidence = entry.get("evidence")
        if evidence is not None:
            headers = evidence["headers"]
            rows = evidence["rows"]
            if not evidence.get("caption") or not headers or not rows or any(len(row) != len(headers) for row in rows):
                raise ValueError(f"Invalid practice evidence table in chapter {chapter}")
        choices = entry.get("choices")
        if choices is not None:
            correct = entry.get("correct")
            if not isinstance(correct, int) or not 0 <= correct < len(choices) or len(choices) < 2:
                raise ValueError(f"Invalid practice answer in chapter {chapter}")
            if len({choice["text"] for choice in choices}) != len(choices) or not entry.get("short"):
                raise ValueError(f"Invalid practice choices in chapter {chapter}")
            if any(not choice.get("feedback") for index, choice in enumerate(choices) if index != correct):
                raise ValueError(f"Missing incorrect-choice feedback in chapter {chapter}")
        chapters[chapter][entry["group"]].append(entry)
    for chapter in CHAPTERS:
        formats = {bool(entry.get("choices")) for group in chapters[chapter].values() for entry in group}
        if formats != {False, True}:
            raise ValueError(f"Chapter {chapter} needs both practice formats")
    return chapters


def references():
    video = "External video · YouTube"
    entries = {
        "statchat": (video, "StatChat · Bivariate relationships",
                     "Explore relationships between variables and examples of scatterplots alongside Chapter 5.",
                     [("What is a bivariate relationship?", "https://youtu.be/xWy2PzISjco"),
                      ("Scatterplot examples", "https://youtu.be/F24R1WWqiKM")]),
        "jamovi": ("External tool · Jamovi", "Jamovi",
                   "STAT 117 uses Jamovi for assignments and data analysis. Choose the desktop download for your computer.",
                   [("Open Jamovi downloads", "https://jamovi.org/download.html"),
                    ("Drew University Technology", "https://drew.edu/about/technology-resources/university-technology/")]),
        "moodle": ("External course platform · Drew login required", "Drew Moodle",
                   "Use Moodle for STAT 117 assignment submissions, quizzes, grades, and course announcements.",
                   [("Open Drew Moodle", "https://moodle.drew.edu/")]),
        "calendar": ("External reference · Drew University", "Drew academic calendar",
                     "Review the university calendar for semester dates and deadlines. The Spring syllabus governs the STAT 117 class schedule.",
                     [("Open the Drew CLA academic calendar", "https://drew.edu/academic/office-of-the-registrar/academic-calendars/")]),
        "normal-clt": (video, "Normal distribution and the central limit theorem",
                       "The supplemental video comes from the original Chapters 8 and 9 course guidance. The segment from 16 to 25 minutes is optional.",
                       [("Watch the normal distribution and central limit theorem video", "https://www.youtube.com/watch?v=zeJD6dqJ5lo")]),
        "t-tests": (video, "Chapter 11 · Inference videos",
                    "Pause during the worked examples to try each procedure. The Chapter 11 homework has additional examples.",
                    [("Chapter 11 slides", "https://youtu.be/6NcaTZn0FyI"),
                     ("Confidence interval and hypothesis testing", "https://youtu.be/RZJWNLt6juo"),
                     ("Paired samples t-test", "https://youtu.be/DJUqXXRtSTU"),
                     ("Independent samples t-test", "https://youtu.be/Bd_wv6o1gOs")]),
    }
    return {key: {"label": label, "title": title, "description": description,
                  "links": [(link_title, url, urlsplit(url).hostname) for link_title, url in links]}
            for key, (label, title, description, links) in entries.items()}


def read_catalog():
    index = soup_for(DOCUMENTS_INDEX)
    decks = {}
    for entry in index.select("#lecture-slides a[href]"):
        number = re.match(r"Chapter (\d+)", entry.get_text(strip=True))
        if number:
            decks[int(number.group(1))] = app_link(entry["href"], DOCUMENTS_INDEX)
    related = {
        1: [resource("Jamovi", "/resources/jamovi/"), resource("Assignment 1", f"/{FILES}/assignment/assignment_1.html")],
        3: [resource("Assignment 2 · NYC apartments", f"/{FILES}/assignment/assignment_2.html")],
        4: [resource("Assignment 3 · Song length transformation", f"/{FILES}/assignment/assignment_3.html")],
        5: [resource("StatChat videos", "/resources/statchat/"), resource("Datasets", "/resources/#datasets")],
        6: [resource("Assignment 6 · R in Jamovi", f"/{FILES}/assignment/assignment_6.html")],
        8: [resource("Normal distribution and central limit theorem video", "/resources/normal-clt/")],
        9: [resource("Normal distribution and central limit theorem video", "/resources/normal-clt/")],
        11: [resource("Chapter 11 inference videos", "/resources/t-tests/")],
        13: [resource("Introduction to inferential statistics", "/topics/Intro_to_Inferential.html")],
    }
    questions = read_questions()
    chapters = []
    chapter_search = []
    for number, (title, summary) in CHAPTERS.items():
        url = f"/chapters/{number}/"
        slide = decks[number]
        homework = f"/{FILES}/homework/chapter_{number}.html"
        chapters.append({"number": number, "title": title, "summary": summary, "url": url, "slides": slide,
                         "homework": homework, "questions": questions[number], "related": related.get(number, [])})
        slide_text = text_for_search(soup_for(unquote(slide.lstrip("/"))))
        chapter_search.append(search_row(f"Chapter {number} · {title}", url, f"{summary} {slide_text}"))

    def original_entries(selector):
        return [resource(link.get_text(" ", strip=True), app_link(link["href"], DOCUMENTS_INDEX))
                for link in index.select(selector)]

    assignments = original_entries("#assignment a[href]")
    assignments.insert(3, resource("Assignment 4 · In-class exercise on Moodle", "/resources/moodle/"))
    exams = original_entries("#practice-exams a[href]")
    for item in exams:
        item["pdf"] = item["url"].removesuffix(".html") + ".pdf"
    previous = original_entries("#exam-solutions a[href], #final-exam a[href]")
    for number, item in enumerate(previous[:3], start=1):
        item["title"] = f"Fall 2026 exam {number} solution"
    previous[3]["title"] = "2016 practice final"
    previous[4]["title"] = "2016 practice final solutions"
    previous[4]["note"] = "Correction for Q4(f). At z ≈ −1.04, the left-tail area is about 15%, as requested in the question."

    dataset_page = soup_for(DATA_INDEX).find("main")
    datasets = []
    for link in dataset_page.select("a[href]"):
        target = app_link(link["href"], DATA_INDEX)
        if not target.startswith("/dataset/"):
            continue
        context = link.find_parent("li") or link.parent
        title = link.get_text(" ", strip=True)
        if title == "here":
            title = context.select_one("a[download]").get_text(strip=True).removesuffix(".csv") + " · data dictionary"
        datasets.append(resource(title, target, words=context.get_text(" ", strip=True)))
    datasets.append(resource("Dataset descriptions and sources", path_url(DATA_INDEX)))

    external = references()
    supplemental = [
        resource("Course documents and source notes", path_url(DOCUMENTS_INDEX)),
        resource("Introduction to inferential statistics", "/topics/Intro_to_Inferential.html"),
        resource("USArrests · data notes", "/topics/USArrests_doc.html"),
        resource("Stem and leaf plot handout", path_url(f"{FILES}/all_lectures/Stem and leaf.pdf")),
    ] + [resource(entry["title"], f"/resources/{key}/", words=entry["description"]) for key, entry in external.items()]
    groups = [{"id": "assignments", "title": "Assignments", "items": assignments, "column": "left"},
              {"id": "homework", "title": "Homework", "items": original_entries("#homework a[href]"), "column": "right"},
              {"id": "exams", "title": "Practice exams", "items": exams, "previous": previous, "column": "right"},
              {"id": "datasets", "title": "Datasets", "items": datasets, "column": "left"},
              {"id": "references", "title": "Course references", "items": supplemental, "column": "right"}]
    resource_search = []
    for group in groups:
        for entry in group["items"] + group.get("previous", []):
            path = DOCS / unquote(entry["url"].lstrip("/"))
            words = entry["words"] or (text_for_search(soup_for(path.relative_to(DOCS))) if path.is_file() and path.suffix == ".html" else "")
            resource_search.append(search_row(entry["title"], entry["url"], words, entry["download"], note=entry.get("note")))
    first = soup_for(COURSE_INDEX).find("main")
    description = "".join(str(p) for p in first.find_all("p", recursive=False)
                          if not p.get_text(strip=True).startswith("Welcome"))
    return {"chapters": chapters, "chapter_search": chapter_search, "groups": groups,
            "resource_search": resource_search, "references": external, "description": Markup(description)}
