"""Check the main student journeys against a running static build."""

import argparse
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


CHAPTERS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13]


def check_slide_return(page, base, chapter):
    expect(page).to_have_url(base + f"/chapters/{chapter}/slides/")
    frame = page.frame_locator(".deck-view iframe")
    expect(frame.locator(".reveal")).to_be_visible(timeout=15_000)
    assert frame.locator("html").get_attribute("data-theme") is None
    back = page.get_by_role("link", name=f"Back to Chapter {chapter}")
    expect(back).to_be_in_viewport()
    left, bottom = back.evaluate("link => [link.getBoundingClientRect().left, innerHeight - link.getBoundingClientRect().bottom]")
    assert 0 <= left <= 32 and 0 <= bottom <= 32
    back.press("Enter")
    expect(page).to_have_url(base + f"/chapters/{chapter}/#slides")


def check(page, base):
    failures = []
    page.on("response", lambda response: failures.append((response.status, response.url))
            if response.url.startswith(base + "/") and response.status >= 400
            and urlsplit(response.url).path != "/favicon.ico" else None)
    page.goto(base + "/", wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="Introduction to Statistics")).to_be_visible()
    assert page.locator(".chapter-card").count() == 11
    assert page.locator(".chapter-card").evaluate_all("(cards) => cards.map(card => Number(card.href.split('/').at(-2)))") \
        == CHAPTERS
    page.get_by_role("searchbox").fill("regression")
    expect(page.locator("[data-search-results] a").first).to_have_text("Chapter 6 · Simple linear regression")
    page.get_by_role("searchbox").fill("skewness")
    expect(page.locator("[data-search-results] a").first).to_have_text("Chapter 3 · Locations, spread, and skewness")
    page.get_by_role("searchbox").fill("")

    page.keyboard.press("Tab")
    page.locator(".skip").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#main-content")).to_be_focused()
    page.get_by_label("Appearance").select_option("dark")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.locator(".chapter-card").nth(3).click()
    expect(page).to_have_url(base + "/chapters/4/")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.get_by_role("link", name="Lecture slides", exact=True).click()
    expect(page.frame_locator(".deck-frame").locator(".reveal")).to_be_visible(timeout=15_000)
    assert page.frame_locator(".deck-frame").locator("html").get_attribute("data-theme") is None
    page.get_by_role("link", name="Open full-screen slides").click()
    check_slide_return(page, base, 4)
    check = page.locator("[data-practice]").first
    check.locator("summary").first.click()
    expect(check.locator(".hint p")).to_be_visible()
    check.get_by_label("15", exact=True).check()
    check.get_by_role("button", name="Check answer").click()
    expect(check.get_by_role("status")).to_have_text("Incorrect. That would triple the mean of 5, a different transformation.")
    check.get_by_label("11", exact=True).check()
    check.get_by_role("button", name="Check answer").click()
    expect(check.get_by_role("status")).to_have_text("Correct. The new mean is 11.")
    check.get_by_text("Show detailed explanation").click()
    expect(check.get_by_text("With no scaling", exact=False)).to_be_visible()
    solution = page.locator(".question:not(form)").first
    solution.get_by_text("Reveal solution").click()
    expect(solution.get_by_text("Subtract 1 from every value", exact=False)).to_be_visible()
    page.reload(wait_until="domcontentloaded")
    expect(check.get_by_role("status")).to_be_empty()
    expect(page.get_by_label("Appearance")).to_have_value("dark")
    assert page.evaluate("Object.keys(localStorage).sort()") == ["stat117.appearance"]

    page.get_by_role("link", name="Chapter 4 homework and solutions").click()
    expect(page.locator("#exercise-4\\.1")).to_be_visible()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.get_by_role("navigation", name="Course navigation").get_by_role("link", name="Schedule").click()
    expect(page.get_by_text("Tentative schedule", exact=True)).to_be_visible()
    assert page.locator(".schedule tbody tr").count() >= 25
    expect(page.locator(".schedule a[href='/chapters/4/']").first).to_be_visible()
    page.get_by_role("link", name="View the course syllabus").click()
    expect(page.get_by_role("link", name="Download syllabus PDF")).to_be_visible()
    pdf_path = page.get_by_role("link", name="Download syllabus PDF").get_attribute("href")
    assert page.request.get(base + pdf_path).body().startswith(b"%PDF-")
    page.get_by_role("navigation", name="Course navigation").get_by_role("link", name="Resources").click()
    expect(page.locator(".resource-stack")).to_have_count(2)
    assert [stack.locator("h2").all_text_contents() for stack in page.locator(".resource-stack").all()] == [
        ["Assignments", "Datasets"], ["Homework", "Practice exams", "Course references"],
    ]
    assert page.locator("#homework li a").evaluate_all("links => links.map(link => link.getAttribute('href'))") == [
        f"/teaching/STAT117/course_documents/homework/chapter_{number}.html" for number in CHAPTERS
    ]
    page.get_by_role("searchbox").fill("homework chapter 13")
    expect(page.locator("[data-search-results] a").first).to_have_text("Homework Chapter 13")
    page.get_by_role("searchbox").fill("NBA")
    expect(page.locator("[data-search-results] a[download]").first).to_be_visible()
    page.get_by_role("searchbox").fill("")
    page.get_by_role("link", name="Drew Moodle", exact=True).click()
    expect(page.get_by_text("External course platform · Drew login required")).to_be_visible()
    assert "Assignment 4 is the bivariate relationship in-class exercise." not in page.locator("main").inner_text()
    expect(page.get_by_role("link", name="Open Drew Moodle")).to_have_attribute("href", "https://moodle.drew.edu/")

    page.goto(base + "/chapters/1/", wait_until="domcontentloaded")
    items = page.locator("[data-practice]").filter(has=page.get_by_role("link", name="Exercise 1.6"))
    expect(items).to_have_count(3)
    for question, (answer, distractor, variable, part) in zip(items.all(), [
        ("Continuous", "Nominal", "AGE", "a"), ("Nominal", "Ordinal", "EXTRAC", "b"),
        ("Ordinal", "Continuous", "TIME", "c"),
    ], strict=True):
        expect(question.get_by_role("link", name=f"Exercise 1.6 · part {part}")).to_have_attribute(
            "href", "/teaching/STAT117/course_documents/homework/chapter_1.html#exercise-1.6"
        )
        question.get_by_text("Show hint", exact=True).click()
        expect(question.locator(".hint p")).to_be_visible()
        question.get_by_label(distractor, exact=True).check()
        question.get_by_role("button", name="Check answer").click()
        assert question.get_by_role("status").inner_text().startswith("Incorrect. ")
        question.get_by_label(answer, exact=True).check()
        question.get_by_role("button", name="Check answer").click()
        expect(question.get_by_role("status")).to_have_text(f"Correct. {variable} is {answer.lower()}.")
        question.get_by_text("Show detailed explanation").click()
        expect(question.locator("[data-explanation] p")).to_be_visible()
    page.get_by_text("Reveal solution", exact=True).click()
    expect(page.get_by_text("Both are continuous in the exercise.", exact=False)).to_be_visible()

    picker = page.get_by_label("Appearance")
    assert picker.locator("option").all_text_contents() == ["Default", "Green", "Pink", "Light", "Dark", "Blue", "Lavender", "Amber"]
    for value, font in [("default", "system-ui"), ("plant", "Georgia"), ("cozy", "DM Sans"),
                        ("light", "system-ui"), ("dark", "system-ui"), ("blue", "Atkinson Hyperlegible"),
                        ("lavender", "Lora"), ("amber", "Crimson Pro")]:
        picker.select_option(value)
        expect(page.locator("html")).to_have_attribute("data-theme", value)
        assert font in page.locator("h1").evaluate("heading => getComputedStyle(heading).fontFamily")
        assert page.evaluate("localStorage.getItem('stat117.appearance')") == value
        if value in {"cozy", "blue", "lavender", "amber"}:
            assert page.evaluate("async font => (await document.fonts.load(`700 24px '${font}'`)).length", font) == 1
    page.reload(wait_until="domcontentloaded")
    expect(picker).to_have_value("amber")
    assert page.evaluate("Object.fromEntries(Object.entries(localStorage))") == {
        "stat117.appearance": "amber",
        "quarto-persistent-tabsets-data": "{}",
    }
    assert not failures, failures


def check_mobile(page, base):
    for route in ("/", "/chapters/4/", "/schedule/", "/syllabus/", "/resources/"):
        page.goto(base + route, wait_until="domcontentloaded")
        width, scroll = page.evaluate("() => [document.documentElement.clientWidth, document.documentElement.scrollWidth]")
        assert width == scroll, (route, width, scroll)
    titles = page.locator("[data-resource-grid] > section h2").all_text_contents()
    assert titles == ["Assignments", "Homework", "Practice exams", "Datasets", "Course references"]
    expect(page.get_by_label("Appearance")).to_be_visible()
    page.goto(base + "/chapters/13/slides/", wait_until="domcontentloaded")
    check_slide_return(page, base, 13)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Address of the local or authorized staging build")
    parser.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--executable", help="Use an installed browser executable")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        options = {"executable_path": args.executable} if args.executable else {}
        browser = getattr(playwright, args.engine).launch(**options)
        desktop = browser.new_page(viewport={"width": 1360, "height": 900})
        check(desktop, args.url.rstrip("/"))
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
        check_mobile(mobile, args.url.rstrip("/"))
        print(f"Passed desktop and 390px mobile viewport checks on {args.engine} {browser.version}")
        browser.close()
