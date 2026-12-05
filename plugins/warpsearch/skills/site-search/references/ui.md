# Search box UI

## Instant results without race conditions (vanilla JS)

```html
<div class="search" role="search">
  <label for="q" class="visually-hidden">Search the docs</label>
  <input id="q" type="search" autocomplete="off" role="combobox"
         aria-expanded="false" aria-controls="results" aria-autocomplete="list"
         placeholder="Search docs (press /)">
  <ul id="results" role="listbox" hidden></ul>
</div>
<script>
const input = document.getElementById("q");
const list = document.getElementById("results");
let timer, controller, active = -1;

input.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(run, 200);                    // debounce
});

async function run() {
  const q = input.value.trim();
  if (q.length < 2) return render([]);
  controller?.abort();                             // drop the stale request
  controller = new AbortController();
  try {
    const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`, { signal: controller.signal });
    if (!res.ok) return render([], "Search is unavailable, try again.");
    const { hits } = await res.json();
    render(hits, hits.length ? null : `No results for “${q}”.`);
  } catch (e) {
    if (e.name !== "AbortError") render([], "Search is unavailable, try again.");
  }
}

function render(hits, message) {
  active = -1;
  list.replaceChildren(...hits.map((h, i) => {
    const li = document.createElement("li");
    li.id = `r${i}`; li.setAttribute("role", "option");
    const a = document.createElement("a");
    a.href = h.url;
    const crumb = document.createElement("small");
    crumb.textContent = h.hierarchy.join(" › ");
    const title = document.createElement("strong");
    title.textContent = h.section_title;
    const snippet = document.createElement("p");
    snippet.innerHTML = h.snippet;                 // only if the server escapes text and adds <mark> itself
    a.append(crumb, title, snippet); li.append(a);
    return li;
  }));
  if (message) { const li = document.createElement("li"); li.textContent = message; list.append(li); }
  list.hidden = !hits.length && !message;
  input.setAttribute("aria-expanded", String(!list.hidden));
}

input.addEventListener("keydown", (e) => {
  const items = list.querySelectorAll("[role=option]");
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    active = (active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
    items.forEach((el, i) => el.setAttribute("aria-selected", String(i === active)));
    input.setAttribute("aria-activedescendant", items[active]?.id ?? "");
  } else if (e.key === "Enter" && active >= 0) {
    e.preventDefault(); items[active].querySelector("a").click();
  } else if (e.key === "Escape") {
    list.hidden = true; input.setAttribute("aria-expanded", "false");
  }
});

document.addEventListener("keydown", (e) => {
  if ((e.key === "/" && !/input|textarea/i.test(document.activeElement.tagName)) ||
      (e.key.toLowerCase() === "k" && (e.metaKey || e.ctrlKey))) {
    e.preventDefault(); input.focus();
  }
});
</script>
```

## The backend endpoint

- `GET /api/search?q=&type=&version=`. The server adds the filters that can't be skipped
  (`lang`, the current version, permissions) and calls the engine with a **read-only** key from
  configuration.
- Cap `q` at about 200 characters and page size at about 20. Return `url`, `hierarchy`,
  `section_title` and `snippet` only.
- Snippets: ask the engine for highlights with escaping on (the engine HTML-escapes the text
  and inserts `<mark>`). Never build the snippet HTML from raw content in the browser.
- Cache identical queries for 30–60 s at the edge. Docs traffic is very repetitive.

## Full results page

`/search?q=…&type=…` renders the same results with filters (content type, version, language),
pagination and the total count. The URL is the state, so users can share and bookmark it.
