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
- Add or review an item in [questions.json](questions.json) with its existing source exercise or slide anchor. The build requires both practice formats for every chapter and verifies the source links.
- The generator stages tracked course documents and assets only. The original slides and supporting files are verified byte-for-byte. The main content of styled Quarto pages is checked after approved link rebasing. The original source site remains on the archive-12-23 branch.

## Verification

With the preview running, run the browser and load checks from the repository root.

~~~text
python app/check_browser.py http://127.0.0.1:8770
python app/load_check.py http://127.0.0.1:8770
~~~

The browser check covers the chapter catalog, schedule, downloads, course documents, search, theme persistence, and both practice formats. The load check starts 60 simulated sessions together, runs ten minutes of mixed browsing and downloads, and then opens a heavier lesson from all 60 sessions. The loopback run establishes a local baseline. Repeat capacity checks on the authorized pilot origin when it is available. For an HTTPS pilot protected by Cloudflare Access, the load check accepts an authorized service token from the STAT117_ACCESS_CLIENT_ID and STAT117_ACCESS_CLIENT_SECRET environment variables.

## Pilot and production

The GitHub Actions workflow builds and validates the app on experimentation, on main, and for pull requests to main. It publishes only from main after the owner enables the STAT117_PAGES_ENABLED repository variable in conjunction with approval to change the Pages source to GitHub Actions. Until then, the current branch-based Pages release serves its existing artifact. [GitHub Pages workflow setup](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

For the owner-only pilot, use the owner's Cloudflare Free account and protect the stat117-pilot Worker with Cloudflare Access before exposing its hostname. Build with the pilot's exact HTTPS origin, then deploy the static assets using the repository's Wrangler configuration. After publication, check access both as the owner and while signed out. [Static assets deployment](https://developers.cloudflare.com/workers/static-assets/get-started/) · [Cloudflare Access for Workers](https://developers.cloudflare.com/workers/configuration/cloudflare-access/)

After the pilot and owner approval to cut over, publish the validated main build at the existing GitHub Pages address. Restore the last approved deployment on a release regression. The archive-12-23 branch with its docs directory provides the archived source and pre-cutover artifact.
