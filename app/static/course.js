"use strict";

for (const practice of document.querySelectorAll("[data-practice]")) {
  const feedback = practice.querySelector(".feedback");
  const explanation = practice.querySelector("[data-explanation]");
  practice.addEventListener("submit", (event) => {
    event.preventDefault();
    const choice = practice.querySelector("input:checked");
    if (!choice) return;
    const correct = choice.value === practice.dataset.answer;
    feedback.textContent = correct
      ? "Correct. " + practice.dataset.correct
      : "Incorrect. " + choice.dataset.feedback;
    explanation.hidden = !correct;
    if (!correct) explanation.open = false;
  });
}

const preview = document.querySelector("[data-slides]");
if (preview) {
  preview.hidden = false;
  preview.addEventListener("toggle", () => {
    const frame = preview.querySelector("iframe");
    if (preview.open && !frame.hasAttribute("src")) frame.src = frame.dataset.src;
  });
  document.querySelector("[data-open-slides]").addEventListener("click", () => {
    preview.open = true;
  });
}

const search = document.querySelector("[data-search]");
if (search) {
  const input = search.querySelector("input");
  const results = search.querySelector("[data-search-results]");
  const status = search.querySelector("[data-search-count]");
  const initial = status.textContent;
  const catalog = document.querySelector("[data-catalog]");
  const index = JSON.parse(search.querySelector("[data-search-index]").textContent);
  search.hidden = false;
  input.addEventListener("input", () => {
    const query = input.value.trim().toLocaleLowerCase();
    const terms = query.split(/\s+/);
    catalog.hidden = Boolean(query);
    results.hidden = !query;
    results.replaceChildren();
    if (!query) {
      status.textContent = initial;
      return;
    }
    const titleMatches = [];
    const textMatches = [];
    for (const row of index) {
      const [title, , body] = row;
      const titleText = title.toLocaleLowerCase();
      if (terms.every((term) => titleText.includes(term))) {
        titleMatches.push(row);
      } else if (terms.every((term) => titleText.includes(term) || body.includes(term))) {
        textMatches.push(row);
      }
    }
    for (const [title, url, , download, note] of titleMatches.concat(textMatches)) {
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.textContent = title;
      link.href = url;
      if (download) link.download = "";
      item.append(link);
      if (note) {
        const correction = document.createElement("span");
        correction.className = "resource-type resource-note";
        correction.textContent = note;
        item.append(correction);
      }
      results.append(item);
    }
    const count = results.childElementCount;
    status.textContent = count === 1 ? "1 result" : count + " results";
  });
}

const resourceGrid = document.querySelector("[data-resource-grid]");
if (resourceGrid) {
  const narrow = matchMedia("(max-width: 34rem)");
  const cards = [...resourceGrid.querySelectorAll("[data-resource-column]")];
  const columns = {left: document.createElement("div"), right: document.createElement("div")};
  const stacks = Object.values(columns);
  for (const stack of stacks) stack.className = "resource-stack";
  const arrange = () => {
    if (narrow.matches) {
      resourceGrid.replaceChildren(...cards);
      return;
    }
    for (const card of cards) columns[card.dataset.resourceColumn].append(card);
    resourceGrid.replaceChildren(...stacks);
  };
  narrow.addEventListener("change", arrange);
  arrange();
}
