#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"

slides=(
  "teaching/STAT117/course_documents/all_lectures/chapter_1_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/chapter_2_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/chapter_3_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/chapter_4_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/chapter_5_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/chapter_6_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/chapter_7_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/chapter_8_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/Chapter_9_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/Chapter_11_slide.qmd"
  "teaching/STAT117/course_documents/all_lectures/Chapter_13_slide.qmd"
)

for rel in "${slides[@]}"; do
  if [ ! -f "$root/$rel" ]; then
    printf 'Skipping missing slide source: %s\n' "$rel"
    continue
  fi

  dir="$(dirname "$rel")"
  file="$(basename "$rel")"
  base="${file%.qmd}"

  (
    cd "$root/$dir"
    quarto render "$file" --to revealjs

    dest="$root/docs/$dir"
    mkdir -p "$dest"
    cp "$base.html" "$dest/$base.html"
    if [ -f "$base.css" ]; then
      cp "$base.css" "$dest/$base.css"
    fi
    rm -rf "$dest/${base}_files"
    if [ -d "${base}_files" ]; then
      cp -R "${base}_files" "$dest/${base}_files"
    fi
    find . -maxdepth 1 -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.gif' -o -iname '*.pdf' \) -exec cp {} "$dest/" \;
    rm -f "$dest/$file"

  )
done
