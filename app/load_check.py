"""Exercise an authorized static build with 60 simulated browsing sessions."""

import argparse
import json
import os
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from math import ceil
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


SESSIONS = 60
CHAPTERS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13)
DECK = "/teaching/STAT117/course_documents/all_lectures/chapter_4_slide.html"
PDF = "/teaching/STAT117/SP2027_STAT117_003_syllabus.pdf"
DATA = "/dataset/AllCountries.csv"
HEAVY = "/topics/Intro_to_Inferential.html"


class SameOriginRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, new_url):
        previous = urlsplit(request.full_url)
        target = urlsplit(new_url)
        if (target.scheme, target.netloc) != (previous.scheme, previous.netloc):
            return None
        return super().redirect_request(request, file, code, message, headers, new_url)


class Session:
    def __init__(self, origin, credentials):
        self.origin = origin
        self.http = build_opener(SameOriginRedirect)
        self.credentials = credentials
        self.cache = {}
        self.latencies = []

    def fetch(self, path, *, warm=False, measure=True):
        start = time.perf_counter()
        headers = dict(self.credentials)
        if warm and path in self.cache:
            headers["If-Modified-Since"] = self.cache[path]
        try:
            with self.http.open(Request(self.origin + path, headers=headers), timeout=20) as response:
                downloaded = 0
                while (block := response.read(65536)):
                    downloaded += len(block)
                expected = response.headers.get("Content-Length")
                if downloaded == 0 or expected is not None and downloaded != int(expected):
                    raise ValueError(f"Incomplete response for {path}")
                if modified := response.headers.get("Last-Modified"):
                    self.cache[path] = modified
        except HTTPError as error:
            if error.code != 304 or "If-Modified-Since" not in headers:
                raise
        elapsed = time.perf_counter() - start
        if measure:
            self.latencies.append(elapsed)
        return elapsed


def simultaneous(function):
    start = threading.Barrier(SESSIONS)

    def visit(number):
        start.wait(timeout=30)
        return function(number)

    with ThreadPoolExecutor(max_workers=SESSIONS) as executor:
        return list(executor.map(visit, range(SESSIONS)))


def p95(values):
    return round(sorted(values)[ceil(len(values) * .95) - 1] * 1000, 2)


def exercise(origin, seconds, credentials):
    sessions = [Session(origin, credentials) for _ in range(SESSIONS)]

    def classroom_start(number):
        sessions[number].fetch("/")
        for path in ("/assets/course.css", "/assets/appearance.js", "/assets/course.js"):
            sessions[number].fetch(path, measure=False)

    simultaneous(classroom_start)
    startup = [each.latencies[0] for each in sessions]
    warm = simultaneous(lambda number: sessions[number].fetch("/", warm=True))
    deadline = time.monotonic() + seconds

    def mixed(number):
        rng = random.Random(number)
        client = sessions[number]
        paths = ["/schedule/", "/syllabus/", "/resources/", DECK, PDF, DATA]
        paths.extend(f"/chapters/{chapter}/" for chapter in CHAPTERS)
        while time.monotonic() < deadline:
            path = rng.choice(paths)
            client.fetch(path, warm=rng.choice((True, False)), measure=path not in {PDF, DATA})
            time.sleep(rng.uniform(1.5, 3))

    simultaneous(mixed)
    heavy = simultaneous(lambda number: sessions[number].fetch(HEAVY, measure=False))
    navigations = [value for each in sessions for value in each.latencies]
    results = {
        "sessions": SESSIONS,
        "mixed_navigation_seconds": seconds,
        "html_responses": len(navigations),
        "cold_start_p95_ms": p95(startup),
        "warm_start_p95_ms": p95(warm),
        "all_html_p95_ms": p95(navigations),
        "heavy_file_p95_ms": p95(heavy),
        "unexpected_errors": 0,
    }
    print(json.dumps(results, indent=2))
    if results["all_html_p95_ms"] >= 1000 or results["cold_start_p95_ms"] >= 1000:
        raise SystemExit("The HTML response-time target was missed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Use the local preview or an app staging origin you own")
    parser.add_argument("--seconds", default=600, type=int, help="Duration of mixed navigation")
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("The mixed navigation duration must be positive")
    client_id = os.environ.get("STAT117_ACCESS_CLIENT_ID")
    secret = os.environ.get("STAT117_ACCESS_CLIENT_SECRET")
    if bool(client_id) != bool(secret):
        parser.error("Supply both Access service token values or neither")
    if client_id and urlsplit(args.url).scheme != "https":
        parser.error("An Access service token requires an HTTPS staging origin")
    credentials = {"CF-Access-Client-Id": client_id, "CF-Access-Client-Secret": secret} if client_id else {}
    exercise(args.url.rstrip("/"), args.seconds, credentials)
