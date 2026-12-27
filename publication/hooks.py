"""MkDocs hook: build the home spotlight + "More from the Lab" grid from the
posts the blog plugin actually publishes (so a future-dated post shows up on
the home by itself once its date has passed and the site is rebuilt).

Posts are read from the Material blog plugin's resolved list, which already
honours drafts and `draft_if_future_date`. The home page marks where the
generated blocks go:

    <!-- home:spotlight --> ... <!-- /home:spotlight -->
    <!-- home:grid --> ... <!-- /home:grid -->
"""

import re

SPOT_START = "<!-- home:spotlight -->"
SPOT_END = "<!-- /home:spotlight -->"
GRID_START = "<!-- home:grid -->"
GRID_END = "<!-- /home:grid -->"
GRID_SIZE = 3


def _first_image(md: str) -> str:
    m = re.search(r"!\[[^\]]*\]\(([^)\s]+)", md)
    if not m:
        return ""
    path = m.group(1)
    while path.startswith("../"):
        path = path[3:]
    return path


def _clean(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_`]", "", text)
    return text.strip()


def _blurb(post) -> str:
    meta = post.meta or {}
    excerpt = meta.get("excerpt")
    if excerpt:
        return _clean(str(excerpt))
    lines = post.markdown.splitlines()
    # italic standfirst line (e.g. "Three tools, one idea: ...")
    for line in lines:
        s = line.strip()
        if len(s) > 2 and s.startswith("*") and s.endswith("*") and not s.startswith("**"):
            return _clean(s.strip("*").strip())
    # first plain paragraph
    for line in lines:
        s = line.strip()
        if not s or s.startswith(("#", "!", "<", "*", "|", "-", ">", "```")):
            continue
        return _clean(s)
    return ""


def _date(post, fmt: str) -> str:
    return post.config.date.created.strftime(fmt)


def _posts(config):
    plugin = config.plugins.get("material/blog") or config.plugins.get("blog")
    blog = getattr(plugin, "blog", None)
    return list(getattr(blog, "posts", []) or [])


def _spotlight_html(post) -> str:
    meta = post.meta or {}
    title = meta.get("title") or post.title or ""
    issue = meta.get("issue")
    eyebrow = f"Issue {issue} · Latest from the Lab" if issue else "Latest from the Lab"
    img = _first_image(post.markdown)
    blurb = _blurb(post)
    url = post.url
    date = _date(post, "%B %-d, %Y")
    return (
        '<div class="pa-spotlight">\n'
        f'<a class="pa-spotlight__media" href="{url}">'
        f'<img src="{img}" alt="" /></a>\n'
        '<div class="pa-spotlight__body">\n'
        f'<span class="pa-eyebrow">{eyebrow}</span>\n'
        f'<h2><a href="{url}">{title}</a></h2>\n'
        f'<p class="pa-spotlight__blurb">{blurb}</p>\n'
        f'<span class="pa-meta">{date}</span>\n'
        f'<a class="pa-readmore" href="{url}">Read the issue →</a>\n'
        "</div>\n"
        "</div>"
    )


def _card_html(post) -> str:
    meta = post.meta or {}
    title = meta.get("title") or post.title or ""
    return (
        f'<a class="pa-card" href="{post.url}">\n'
        f'<img src="{_first_image(post.markdown)}" alt="" />\n'
        f'<span class="pa-card__meta">{_date(post, "%b %-d, %Y")}</span>\n'
        f'<span class="pa-card__title">{title}</span>\n'
        "</a>\n"
    )


def _replace_block(md: str, start: str, end: str, content: str) -> str:
    i = md.find(start)
    j = md.find(end)
    if i == -1 or j == -1 or j < i:
        return md
    return md[: i + len(start)] + "\n" + content + "\n" + md[j:]


def on_page_markdown(markdown, **kwargs):
    page = kwargs["page"]
    config = kwargs["config"]
    if page.file.src_uri != "index.md":
        return markdown
    posts = _posts(config)
    if not posts:
        return markdown
    spotlight = _spotlight_html(posts[0])
    grid = "\n".join(_card_html(p) for p in posts[1 : 1 + GRID_SIZE])
    markdown = _replace_block(markdown, SPOT_START, SPOT_END, spotlight)
    markdown = _replace_block(markdown, GRID_START, GRID_END, grid)
    return markdown
