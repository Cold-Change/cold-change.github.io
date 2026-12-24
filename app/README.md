# STAT 117 static catalog

The catalog uses Python, plain HTML templates, shared CSS, and browser JavaScript. Quarto continues to supply the course documents and lecture slides. Student-facing files are built to the ignored _site/stat117 directory.

## Build and preview

From the repository root, create a local Python environment and install the requirements.

~~~text
python -m pip install -r app/requirements.txt
python -m playwright install chromium
python app/build.py --public-url http://127.0.0.1:8770
python app/serve.py
~~~

Open [the local catalog](http://127.0.0.1:8770/). An installed Chrome or Edge executable can be supplied with the build's --chromium option. The address passed to --public-url controls the links inside the downloadable syllabus PDF. Ordinary catalog routes and assets use same-origin paths.

## Edit course content

- Continue editing course material and the schedule in the existing Quarto sources. Commit updated render output with edits that affect imported pages.
- Edit the catalog's chapter and related resource metadata in [content.py](content.py). The build reads titles and files for the homework, assignments, practice exams, and datasets from the existing rendered material.
- Add or review an item in [questions.json](questions.json) using a qualifying exam or final from Resources. Adapt the exam question or subpart in its original scenario. Keep exam attribution in the internal source map, and use slides and homework to verify the answer. The build requires both practice formats for every chapter.
- The generator stages tracked course documents and assets only. The original slides and supporting files are verified byte-for-byte. The main content of styled Quarto pages is checked after approved link rebasing. The original source site remains on the archive-12-23 branch.

## Verification

With the preview running, run the browser and load checks from the repository root.

~~~text
python app/check_browser.py http://127.0.0.1:8770
python app/load_check.py http://127.0.0.1:8770
~~~

The browser check covers the chapter catalog, schedule, downloads, course documents, search, theme persistence, and both practice formats. The load check starts 60 simulated sessions together, runs ten minutes of mixed browsing and downloads, and then opens a heavier lesson from all 60 sessions. Use the loopback preview for a local baseline. Run hosted capacity checks only against an authorized test deployment.

## Production

The GitHub Actions workflow builds and validates the app on `experimentation`, on `main`, and for pull requests to `main`. Use `experimentation` for ongoing development. After the owner approves promotion, a push to `main` publishes the validated build while `STAT117_PAGES_ENABLED` is set to `true`. The public course is available without sign-in. [Public course](https://cold-change.github.io/) · [GitHub Pages workflow setup](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

The former Cloudflare pilot is retired. Check each production release in a signed-out browser and restore the last approved deployment if a release check fails. The `archive-12-23` branch and its `docs` directory preserve the original site.
