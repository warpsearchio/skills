# Getting site content into a search index

All three approaches produce the same section records (see SKILL.md, section 3), so the index
and the UI don't care which one you use.

## Section splitter (Python, works on rendered HTML)

```python
# Requires Beautiful Soup; see setup guidance below.
from bs4 import BeautifulSoup
import re

DROP = "nav, header, footer, aside, script, style, noscript, form, .sidebar, .toc, [aria-hidden=true]"

def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

def sections(url, html, max_chars=2000):
    soup = BeautifulSoup(html, "html.parser")
    if soup.find(attrs={"name": "robots", "content": re.compile("noindex", re.I)}):
        return []
    main = soup.select_one("main, article, [role=main]") or soup.body
    for el in main.select(DROP):
        el.decompose()
    page_title = (soup.find("h1") or soup.title).get_text(" ", strip=True)
    out, current = [], {"anchor": "", "title": page_title, "text": []}

    def flush():
        text = " ".join(current["text"]).strip()
        if text:
            anchor = f"#{current['anchor']}" if current["anchor"] else ""
            out.append({
                "id": url.lstrip("/") + anchor,
                "url": url + anchor,
                "page_title": page_title,
                "section_title": current["title"],
                "content": text[:max_chars],
            })

    for el in main.find_all(["h2", "h3", "p", "li", "td", "pre", "dd"]):
        if el.name in ("h2", "h3"):
            flush()
            title = el.get_text(" ", strip=True)
            current = {"anchor": el.get("id") or slug(title), "title": title, "text": []}
        elif el.name == "pre" and len(el.get_text()) > 3000:
            continue                      # skip huge code blocks
        else:
            current["text"].append(el.get_text(" ", strip=True))
    flush()
    return out
```

Use the heading's real `id` attribute when it has one, so links land on the right anchor.

## Build-time export

Most generators can emit JSON next to the HTML. Two options:
- Run the splitter above over the build output directory (`public/`, `dist/`, `_site/`), mapping
  file paths to URLs. This works with any generator.
- Use a generator hook: Astro integration `astro:build:done`, Docusaurus `postBuild`, MkDocs
  `on_post_build`, Hugo output format `JSON`, or a Next.js script over `.next/server/app/**/*.html`.

Push in CI after deploy, so the index never points at pages that are not live yet:

```bash
python scripts/export_sections.py public/ > sections.ndjson
python scripts/push_sections.py sections.ndjson    # upsert, then delete ids not in this export
```

**Deleting stale records.** Tag each record with a `build_id`. After a full push, delete
records whose `build_id` differs, or diff the ids against the previous export.

## CMS webhooks

| CMS | Event | Action |
|---|---|---|
| WordPress | `save_post`, `transition_post_status`, `deleted_post` | Upsert when published, delete otherwise |
| Contentful | Entry publish / unpublish / delete webhooks | Same |
| Sanity | GROQ-powered webhooks on create, update, delete | Same |
| Strapi | `entry.publish`, `entry.unpublish`, `entry.delete` | Same |
| Umbraco | `ContentPublishedNotification`, `ContentUnpublishedNotification` | Same |

Render the page, or fetch the rendered URL, and split it. Indexing raw CMS rich text misses
the headings and the components the page actually shows.

## Crawler from sitemap.xml

```python
# Requires Requests and Beautiful Soup; see setup guidance below.
import requests, xml.etree.ElementTree as ET, time
from urllib.robotparser import RobotFileParser

NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

def sitemap_urls(sitemap_url):
    root = ET.fromstring(requests.get(sitemap_url, timeout=30).content)
    if root.tag.endswith("sitemapindex"):          # nested sitemaps
        for loc in root.findall("sm:sitemap/sm:loc", NS):
            yield from sitemap_urls(loc.text.strip())
    else:
        for url in root.findall("sm:url", NS):
            lastmod = url.find("sm:lastmod", NS)
            yield url.find("sm:loc", NS).text.strip(), (lastmod.text if lastmod is not None else None)

def crawl(base, since=None, delay=0.5):
    rp = RobotFileParser(base + "/robots.txt"); rp.read()
    for loc, lastmod in sitemap_urls(base + "/sitemap.xml"):
        if since and lastmod and lastmod < since:
            continue                               # incremental crawl
        if not rp.can_fetch("site-search-indexer", loc):
            continue
        r = requests.get(loc, timeout=30, headers={"User-Agent": "site-search-indexer"})
        if r.ok and "text/html" in r.headers.get("content-type", ""):
            yield from sections(loc.replace(base, ""), r.text)
        time.sleep(delay)
```

JavaScript-rendered pages (SPAs) return empty HTML to a plain fetch. Either pre-render them, or
crawl with a headless browser (Playwright) at a low concurrency.

## Dependency setup

Use the upstream installation instructions for
[Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/#installing-beautiful-soup)
and [Requests](https://requests.readthedocs.io/en/latest/user/install/).
