# STAT 117 course project

The public [Introduction to Statistics course](https://cold-change.github.io/) gives students one place to browse Drew University's Spring 2027 STAT 117 Section 003 chapters, slides, assignments, homework, datasets, exam resources, and self-checks. Students can open the course and its hosted downloads without an account. The course meets Tuesday and Thursday, 4:25–5:40 p.m., in Hall of Sciences S4. Office hours and the optional final exam details are to be determined.

## Sources and application

| Path | Responsibility |
| --- | --- |
| `teaching/STAT117/syllabus.qmd` | Course syllabus source and tentative Spring schedule. Keep course dates here and let the app generate its date displays. |
| `teaching/STAT117/` and `docs/teaching/STAT117/` | Quarto course sources and tracked render output. The application rehosts course documents and preserves original slides and support files. |
| `docs/dataset/` and `docs/topics/` | First-party datasets and supplemental course documents. |
| `app/build.py`, `app/content.py`, and `app/templates/` | Static Python and Jinja build, course metadata, link handling, and reused HTML layouts. |
| `app/questions.json` | Chapter question bank. Each chapter has multiple-choice and open-response practice. |
| `app/static/` | Shared CSS, eight appearance themes, local fonts, search, and practice behavior. Appearance is the only persisted student preference. Practice is session-only and ungraded. |
| `app/validate.py`, `app/check_browser.py`, and `app/load_check.py` | Build integrity, browser behavior, and authorized performance checks. |
| `_site/stat117/` | Generated student-facing site and syllabus PDF. Rebuild it from source. |

The curriculum covers Chapters 1–9, 11, and 13 in numerical order. Retain course navigation and local slide files. The theme applies to the application and styled documents. Slide decks and downloadable course materials keep their original presentation.

For chapter practice, use a qualifying question or subpart from an exam or final in Resources and adapt it in its original scenario. Make each question self-contained, verify the explanation against the approved material, and keep exam attribution in the internal review map. Students can retry choices, see feedback and hints, and reveal detailed or open-response solutions.

## Services and workflow

- **GitHub and GitHub Pages.** The repository is `Cold-Change/cold-change.github.io`. Actions validate `experimentation` and `main`. Owner-approved pushes to `main` publish the public site with `STAT117_PAGES_ENABLED=true`. The `archive-12-23` branch preserves the original release.
- **Course links.** The app includes approved links to Drew Moodle, the Drew academic calendar and technology resources, Jamovi, and previously referenced course videos. These are external references. Moodle uses Drew's own sign-in.
- **Cloudflare.** The old Access-gated Workers pilot is retired and its public and preview routes are disabled. The public app runs on GitHub Pages.
- **Student data.** There is currently no app backend, account system, graded progress, or feedback collection service.

Use the commands in [app/README.md](../app/README.md) to build and run the local checks. Review the source and generated behavior before committing. After any approved public deployment, verify the catalog, legacy links, slide return, and representative downloads signed out.

The next pass is an inventory and quality review of the current question bank and review materials. After the owner reviews the evidence and agrees on the fixes, plan a student study section and an accessible feedback form as separate additions.
