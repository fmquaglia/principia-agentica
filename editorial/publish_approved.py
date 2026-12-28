#!/usr/bin/env python3
"""Editorial publish — turn APPROVED PA Posts rows into site posts.

Daily (GitHub Actions). For every PA Posts row with Status=Approved and an
empty URL property (not committed yet):

1. Fetch the page as Notion-flavored Markdown (GET /v1/pages/{id}/markdown v2).
2. Clean it (drop the reviewer note; inject the `pa-issue` eyebrow after the H1).
3. Write publication/docs/blog/posts/<MMDDYY>-<slug>.md with frontmatter
   (date = published_at, title, slug, issue, description from the standfirst).
4. Mark the row's URL property so it is never committed twice.

The workflow then opens a PR (branch protection requires one) and merges it,
and builds + deploys the site. The blog plugin's `draft_if_future_date` keeps
the post hidden until its date; the daily publish cron then makes it live and
hooks.py moves it into the home spotlight.
"""

import json
import os
import re
import sys
import urllib.request
from datetime import date, datetime

import urllib.parse

IMG_RE = re.compile(r"!\[([^\]]*)\]\((https?://[^)\s]+)\)")
IMG_TAG_RE = re.compile(r'<image\s+source="(https?://[^"]+)"[^>]*/?>')
EXT_BY_CTYPE = {
    "image/png": "png", "image/jpeg": "jpg", "image/jpg": "jpg", "image/webp": "webp",
    "image/gif": "gif", "image/svg+xml": "svg", "image/avif": "avif",
}


def _fetch_image(url):
    req = urllib.request.Request(url, headers={"User-Agent": "principia-agentica-editorial/1.0"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = resp.read()
        ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if len(data) > 25 * 1024 * 1024:
        raise RuntimeError("image too large")
    ext = EXT_BY_CTYPE.get(ctype)
    if not ext:
        path = urllib.parse.urlparse(url).path
        ext = (os.path.splitext(path)[1].lstrip(".") or "png").lower()
    return data, (ext if ext in ("png","jpg","jpeg","webp","gif","svg","avif") else "png")


def download_images(md, d, issue_tag):
    """Download http(s) images referenced in md into the repo assets and rewrite
    the references to repo-relative paths. Notion file URLs are pre-signed and
    expire, so they cannot stay in the committed post."""
    folder = d.strftime("%m%d%y")
    dest_dir = POSTS_DIR.parent.parent / "assets" / "images" / "blog" / folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    n = [0]

    def repl(m):
        alt, url = m.group(1), m.group(2)
        n[0] += 1
        try:
            data, ext = _fetch_image(url)
            name = f"{issue_tag.lower()}-{n[0]}.{ext}"
            (dest_dir / name).write_bytes(data)
            log(f"image {name} ({len(data)//1024} KB) <- {alt[:40]}")
            return f"![{alt}](../../assets/images/blog/{folder}/{name})"
        except Exception as e:  # keep going; report the failure
            log(f"image download FAILED ({url[:80]}): {e}")
            return m.group(0)

    md = IMG_RE.sub(repl, md)

    def repl_tag(m):
        url = m.group(1)
        n[0] += 1
        try:
            data, ext = _fetch_image(url)
            name = f"{issue_tag.lower()}-{n[0]}.{ext}"
            (dest_dir / name).write_bytes(data)
            log(f"image {name} ({len(data)//1024} KB) <- <image tag>")
            return f"![Figure {n[0]}](../../assets/images/blog/{folder}/{name})"
        except Exception as e:
            log(f"image tag download FAILED ({url[:80]}): {e}")
            return m.group(0)

    return IMG_TAG_RE.sub(repl_tag, md)


# Reuse the HTTP/Notion helpers from the draft job
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draft as D  # noqa: E402

POSTS_DIR = D.ROOT.parent / "publication" / "docs" / "blog" / "posts"
SITE_URL = "https://principia-agentica.io"
DEFAULT_TAGS = ["agents", "featured"]


def page_markdown(page_id):
    url = f"{D.NOTION_API}/pages/{page_id}/markdown?markdown_version=v2"
    res = D._http("GET", url, headers={
        "Authorization": f"Bearer {D.NOTION_TOKEN}",
        "Notion-Version": D.NOTION_VERSION,
    })
    return res.get("markdown") or ""


def strip_tags(text):
    return re.sub(r"<[^>]+>", "", text).strip()


def clean_body(md):
    md = md.replace("\r\n", "\n")
    lines = md.split("\n")
    out = []
    for ln in lines:
        # drop the automated-draft note (first paragraph) and any leading blanks
        if not out and ln.strip().startswith("Automated draft"):
            continue
        if not out and not ln.strip():
            continue
        out.append(ln)
    md = "\n".join(out).strip()
    return md


def h1_and_body(md):
    lines = md.split("\n")
    title = ""
    for i, ln in enumerate(lines):
        if ln.startswith("# "):
            title = ln[2:].strip()
            break
    return title, md


def inject_issue(md, issue_tag):
    lines = md.split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith("# "):
            lines.insert(i + 1, "")
            lines.insert(i + 2, f'<div class="pa-issue">Issue {issue_tag}</div>')
            break
    return "\n".join(lines)


def description_of(md):
    m = re.search(r"<i>(.*?)</i>", md) or re.search(r"^\*(.+)\*\s*$", md, re.M)
    if not m:
        return ""
    return strip_tags(m.group(1))[:200]


def slugify(text):
    t = text.lower()
    t = re.sub(r"[^a-z0-9]+", "-", t)
    return t.strip("-")[:80]


def yaml_str(s):
    return json.dumps(s, ensure_ascii=False)


def main():
    if not D.NOTION_TOKEN:
        raise SystemExit("NOTION_TOKEN is not set")
    posts = D.query_all(D.POSTS_DS)
    approved = []
    for pg in posts:
        p = pg.get("properties", {})
        if D.pstatus(p.get("Status")) != "Approved":
            continue
        if (p.get("URL") or {}).get("url"):
            continue  # already committed
        approved.append(pg)
    log(f"approved rows to commit: {len(approved)}")
    if not approved:
        return 0

    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    for pg in approved:
        p = pg.get("properties", {})
        page_id = pg["id"]
        row_title = D.ptext(p.get("Title"))
        issue_num = D.pnum(p.get("Issue"))
        issue_tag = f"P{int(issue_num):02d}" if issue_num else "P??"
        pub = D.pdate(p.get("published_at"))
        d = D.parse_day(pub)
        if not d:
            log(f"skip {row_title}: no published_at")
            continue
        md = clean_body(page_markdown(page_id))
        if not md.strip():
            log(f"skip {row_title}: empty page markdown")
            continue
        h1, _ = h1_and_body(md)
        title = h1 or re.sub(r"\s+—\s+P\d+$", "", row_title).strip()
        slug_prop = D.ptext(p.get("Slug"))
        slug = slugify(slug_prop or title)
        md = inject_issue(md, issue_tag)
        md = download_images(md, d, issue_tag)
        desc = description_of(md)
        fm = [
            "---",
            f"date: {d.isoformat()}",
            f"title: {yaml_str(title)}",
            f"slug: {slug}",
            f"issue: {issue_tag}",
            f"tags: [{', '.join(DEFAULT_TAGS)}]",
            "author: Fabricio Q",
            f"description: {yaml_str(desc)}",
            "---",
            "",
        ]
        filename = f"{d.strftime('%m%d%y')}-{slug}.md"
        path = POSTS_DIR / filename
        path.write_text("\n".join(fm) + "\n" + md + "\n", encoding="utf-8")
        log(f"wrote {path.name} ({len(md)} chars) <- {row_title}")
        url = f"{SITE_URL}/blog/{d.strftime('%Y/%m/%d')}/{slug}/"
        D.notion("PATCH", f"/pages/{page_id}", {
            "properties": {"URL": {"url": url}},
        })
        log(f"marked {issue_tag} URL={url}")
    return 0


def log(*a):
    print(*a, flush=True)


if __name__ == "__main__":
    sys.exit(main())
