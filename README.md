# Jared Simonetti

Personal website built with Quarto. The Teaching section lists STAT 117 Introduction to Statistics for Spring 2027.

- [Published site](https://cold-change.github.io/)
- [Editable course files](teaching/STAT117/)
- [Original course source](https://github.com/lu08/lu08.github.io/tree/ade5dfef9ba22fd84e1ec54fe7c010fb4c6367ac/teaching/STAT117)
- [STAT 117 catalog build and pilot](app/README.md)

## Local preview

From the repository root, serve the rendered pages with Python.

```text
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open `http://127.0.0.1:8000/`.

## Build and publish

Edit the Quarto source in this checkout. The STAT 117 source lives in
[teaching/STAT117](teaching/STAT117/), and the shared datasets are in
[dataset](dataset/).

Run `quarto render` from the repository root to rebuild the site into
[docs](docs/). The post-render script builds the lecture slides and copies
their assets into the published folder. When making targeted edits, render
the affected pages and preview the result locally.

Commit the source edits and their updated files in `docs/`, then push to
`main`. GitHub Pages publishes `main` from `/docs`, so the same push updates
the website.
