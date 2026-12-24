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


def check_practice_bank(page, base):
    multiple_choice = open_response = 0
    for chapter in CHAPTERS:
        page.goto(base + f"/chapters/{chapter}/", wait_until="domcontentloaded")
        practice = page.get_by_role("region", name="Practice", exact=True)
        expect(practice.get_by_role("link")).to_have_count(0)
        choices = practice.locator("[data-practice]").all()
        open_questions = practice.locator(".question:not(form)").all()
        assert choices and open_questions, chapter
        multiple_choice += len(choices)
        open_response += len(open_questions)
        for question in choices:
            question.get_by_text("Show hint", exact=True).click()
            expect(question.locator(".hint p")).to_be_visible()
            correct = question.get_attribute("data-answer")
            button = question.get_by_role("button", name="Check answer")
            for choice in question.get_by_role("radio").all():
                if choice.get_attribute("value") == correct:
                    continue
                choice.check()
                button.click()
                expect(question.get_by_role("status")).to_have_text("Incorrect. " + choice.get_attribute("data-feedback"))
                expect(question.locator("[data-explanation]")).to_be_hidden()
            question.locator(f'input[value="{correct}"]').check()
            button.click()
            expect(question.get_by_role("status")).to_have_text("Correct. " + question.get_attribute("data-correct"))
            question.get_by_text("Show detailed explanation").click()
            expect(question.locator("[data-explanation] p")).to_be_visible()
        for question in open_questions:
            question.get_by_text("Show hint", exact=True).click()
            expect(question.locator(".hint p")).to_be_visible()
            question.get_by_text("Reveal solution", exact=True).click()
            expect(question.locator("details:not(.hint) p")).to_be_visible()
        if chapter in (2, 8):
            title = "Reported cumulative percentages" if chapter == 2 else "Standard normal left-tail areas"
            expect(practice.get_by_role("table", name=title)).to_be_visible()
    assert (multiple_choice, open_response) == (15, 15)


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
    check.get_by_label("8.63", exact=True).check()
    check.get_by_role("button", name="Check answer").click()
    expect(check.get_by_role("status")).to_have_text("Incorrect. 8.63 would result from adding 5.")
    check.get_by_label("−1.37", exact=True).check()
    check.get_by_role("button", name="Check answer").click()
    expect(check.get_by_role("status")).to_have_text("Correct. −1.37.")
    check.get_by_text("Show detailed explanation").click()
    expect(check.get_by_text("Subtracting 5 from every value", exact=False)).to_be_visible()
    solution = page.locator(".question:not(form)").first
    solution.get_by_text("Reveal solution").click()
    expect(solution.get_by_text("The respondent reported 53.84 hours", exact=False)).to_be_visible()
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
    materials = page.get_by_role("article", name="Syllabus text").get_by_text("Use the chapter catalog", exact=False)
    expect(materials.get_by_role("link", name="chapter catalog")).to_have_attribute("href", "/")
    expect(materials.get_by_role("link", name="course schedule")).to_have_attribute("href", "/schedule/")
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
    final = page.get_by_role("link", name="2016 practice final solutions", exact=True)
    expect(final.locator("..").get_by_text("Correction for Q4(f).", exact=False)).to_be_visible()
    page.get_by_role("searchbox").fill("2016 practice final solutions")
    expect(final.locator("..").get_by_text("Correction for Q4(f).", exact=False)).to_be_visible()
    page.get_by_role("searchbox").fill("homework chapter 13")
    expect(page.locator("[data-search-results] a").first).to_have_text("Homework Chapter 13")
    page.get_by_role("searchbox").fill("NBA")
    expect(page.locator("[data-search-results] a[download]").first).to_be_visible()
    page.get_by_role("searchbox").fill("")
    page.get_by_role("link", name="Drew Moodle", exact=True).click()
    expect(page.get_by_text("External course platform · Drew login required")).to_be_visible()
    assert "Assignment 4 is the bivariate relationship in-class exercise." not in page.locator("main").inner_text()
    expect(page.get_by_role("link", name="Open Drew Moodle")).to_have_attribute("href", "https://moodle.drew.edu/")

    page.goto(base + "/teaching/STAT117/course_documents/homework/chapter_5.html#exercise-5.16", wait_until="domcontentloaded")
    solution_516 = page.locator('[id="exercise-5.16"] details')
    solution_516.locator("summary").click()
    expect(solution_516.get_by_text("Correction for Exercise 5.16.", exact=False)).to_contain_text("46.0%")

    check_practice_bank(page, base)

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
    for route in ("/", "/chapters/2/", "/chapters/4/", "/chapters/8/", "/schedule/", "/syllabus/", "/resources/"):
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
