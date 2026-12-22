# Jared Simonetti

Personal website built with Quarto. The Teaching section lists STAT 117 Introduction to Statistics for Spring 2027.

- [Published site](https://cold-change.github.io/)
- [Editable course files](teaching/STAT117/)
- [Original course source](https://github.com/lu08/lu08.github.io/tree/ade5dfef9ba22fd84e1ec54fe7c010fb4c6367ac/teaching/STAT117)

## Local preview

From the repository root, serve the rendered pages with Python.

```text
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open `http://127.0.0.1:8000/`.

## Publish updates

After committing updates to the rendered files in `docs/`, publish them to the [hosting repository](https://github.com/Cold-Change/cold-change.github.io).

```text
git subtree push --prefix docs https://github.com/Cold-Change/cold-change.github.io.git main
```
