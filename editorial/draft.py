#!/usr/bin/env python3
"""Editorial job — propose the next Principia Agéntica issue.

Daily (GitHub Actions). It only creates a DRAFT in the Notion "PA Posts"
database and notifies via Telegram; nothing is committed to the site repo here.

Steps
1. Read the shared public pool (Notion Spark Capture) and the PA Posts database.
2. Pick candidates: last N days, Audience in {Engineering/Arch, Business/Marketing},
   Status Vibrating/Forged, not already used by an AAI post (sparks relation).
3. Ask the model to choose a theme + 3–4 deep-dive clusters + 4–6 links.
4. Ask the model to write the draft in Fabricio's voice (editorial/writer_prompt.md).
5. Create the PA Posts row (Status=Draft, Issue=N+1, published_at=next Tuesday,
   sparks relation to everything used) with the markdown in the page body.
6. Notify Telegram.

Idempotent: if a non-discarded post already targets the next Tuesday, it exits 0.
Set FORCE=1 to draft anyway.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

NOTION_VERSION = "2026-03-11"
NOTION_API = "https://api.notion.com/v1"
SPARKS_DS = "611bd804-9ed2-49c7-bf73-d640f3eacb00"   # Spark Capture (shared pool, read-only)
POSTS_DS = "440cbb6b-b65d-80f0-a37f-000b68ae7d05"    # PA Posts (AAI)

NOTION_TOKEN = os.environ.get("NOTION_TOKEN", "")
LLM_KEY = os.environ.get("NAN_API_KEY") or os.environ.get("LLM_API_KEY", "")
LLM_BASE = os.environ.get("LLM_BASE_URL", "https://api.nan.builders/v1").rstrip("/")
LLM_MODEL = os.environ.get("LLM_MODEL", "glm5.3-flash")
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "")
FORCE = os.environ.get("FORCE", "").strip().lower() in ("1", "true", "yes")

AUDIENCES = {"Engineering/Arch", "Business/Marketing"}
WINDOW_DAYS = int(os.environ.get("WINDOW_DAYS", "14"))
MAX_CANDIDATES = int(os.environ.get("MAX_CANDIDATES", "40"))

ROOT = Path(__file__).resolve().parent


def log(*a):
    print(*a, flush=True)


# --------------------------------------------------------------------------- HTTP

def _http(method, url, headers=None, body=None, retries=4, timeout=60):
    data = None if body is None else json.dumps(body).encode()
    h = dict(headers or {})
    if data is not None:
        h.setdefault("Content-Type", "application/json")
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 529) and attempt < retries:
                time.sleep(2 ** attempt)
                continue
            detail = e.read().decode()[:500] if e.fp else ""
            raise RuntimeError(f"{method} {url} -> HTTP {e.code}: {detail}")
        except urllib.error.URLError as e:
            last = e
            if attempt < retries:
                time.sleep(2 ** attempt)
                continue
            raise
    raise RuntimeError(f"{method} {url} failed: {last}")


def notion(method, path, body=None):
    return _http(method, NOTION_API + path, headers={
        "Authorization": f"Bearer {NOTION_TOKEN}",
        "Notion-Version": NOTION_VERSION,
    }, body=body)


def query_all(data_source_id, page_size=100):
    out, cursor = [], None
    while True:
        body = {"page_size": page_size}
        if cursor:
            body["start_cursor"] = cursor
        page = notion("POST", f"/data_sources/{data_source_id}/query", body)
        out.extend(page.get("results", []))
        if not page.get("has_more"):
            break
        cursor = page.get("next_cursor")
        if not cursor:
            break
    return out


def poll_async(task, tries=40):
    """Poll a Notion async_task until it succeeds or fails."""
    url = task.get("status_url")
    tid = task.get("id")
    for _ in range(tries):
        time.sleep(int(task.get("poll_after_seconds") or 2))
        if url:
            t = _http("GET", url, headers={
                "Authorization": f"Bearer {NOTION_TOKEN}",
                "Notion-Version": NOTION_VERSION,
            })
        else:
            t = notion("GET", f"/async_tasks/{tid}")
        st = t.get("status")
        if st == "succeeded":
            res = t.get("result")
            return res if isinstance(res, dict) else {}
        if st == "failed":
            raise RuntimeError(f"notion async task failed: {json.dumps(t.get('error'))[:400]}")
        task = t
    raise RuntimeError("notion async task timed out")


# ----------------------------------------------------------------- Notion helpers

def ptext(prop):
    """Rich text / title -> plain string."""
    if not prop:
        return ""
    items = prop.get("title") or prop.get("rich_text") or []
    return "".join(i.get("plain_text") or i.get("text", {}).get("content", "") for i in items).strip()


def pselect(prop):
    return ((prop or {}).get("select") or {}).get("name")


def pstatus(prop):
    return ((prop or {}).get("status") or {}).get("name")


def pmulti(prop):
    return [i.get("name") for i in ((prop or {}).get("multi_select") or []) if i.get("name")]


def prelation(prop):
    return [i.get("id") for i in ((prop or {}).get("relation") or []) if i.get("id")]


def pdate(prop):
    d = (prop or {}).get("date") or {}
    return d.get("start")


def pnum(prop):
    return (prop or {}).get("number")


INTERNAL_RE = re.compile(r"\bnovact\b", re.I)


def strip_internal(text):
    """Drop sentences naming internal-only context (a public post never carries it)."""
    if not text or not INTERNAL_RE.search(text):
        return text
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return " ".join(x for x in parts if not INTERNAL_RE.search(x)).strip()


def spark_from_page(page):
    p = page.get("properties", {})
    captured = (p.get("Date Captured") or {}).get("created_time") or page.get("created_time")
    return {
        "id": page["id"],
        "name": ptext(p.get("Name")),
        "url": (p.get("Source URL") or {}).get("url") or "",
        "summary": strip_internal(ptext(p.get("Summary"))),
        "why": strip_internal(ptext(p.get("Why it matters"))),
        "audience": pselect(p.get("Audience")),
        "tags": pmulti(p.get("Tags")),
        "status": pstatus(p.get("Status")),
        "bridge": bool((p.get("Bridge") or {}).get("checkbox")),
        "content_type": pselect(p.get("Content type")),
        "captured": captured,
    }


def parse_day(iso):
    if not iso:
        return None
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).date()
    except ValueError:
        return None


# ------------------------------------------------------------------------ LLM

def llm(system, user, max_tokens=8000, temperature=0.4):
    if not LLM_KEY:
        raise RuntimeError("NAN_API_KEY / LLM_API_KEY is not set")
    body = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    resp = _http("POST", LLM_BASE + "/chat/completions", headers={
        "Authorization": f"Bearer {LLM_KEY}",
    }, body=body, retries=3, timeout=600)
    choice = (resp.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    content = msg.get("content")
    if isinstance(content, list):
        content = "".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    if not content:
        reasoning = msg.get("reasoning_content") or ""
        usage = resp.get("usage") or {}
        raise RuntimeError(
            f"empty model content (finish_reason={choice.get('finish_reason')}, "
            f"reasoning_chars={len(reasoning)}, usage={json.dumps(usage)[:200]})"
        )
    return content


def extract_json(text):
    """First decodable JSON object in the model output."""
    start = text.find("{")
    dec = json.JSONDecoder()
    while start != -1:
        try:
            obj, _ = dec.raw_decode(text[start:])
            if isinstance(obj, dict):
                return obj
        except ValueError:
            pass
        start = text.find("{", start + 1)
    raise ValueError("no JSON object in model output")


# ------------------------------------------------------------------- helpers

def next_tuesday(today):
    days = (1 - today.weekday()) % 7
    if days == 0:
        days = 7
    return today + timedelta(days=days)


def slugify(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:80]


POSTS_DIR = ROOT.parent / "publication" / "docs" / "blog" / "posts"


def previous_promise(target):
    """The 'Next week' teaser of the latest published post before `target`."""
    if not POSTS_DIR.is_dir():
        return ""
    best = None
    for path in sorted(POSTS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        m = re.search(r"^date:\s*['\"]?(\d{4}-\d{2}-\d{2})", text, re.M)
        if not m:
            continue
        d = date.fromisoformat(m.group(1))
        if d >= target:
            continue
        t = re.search(r"^\*Next week[^\n]*\*$", text, re.M)
        teaser = t.group(0).strip("*").strip() if t else ""
        if best is None or d > best[0]:
            best = (d, teaser, path.name)
    if not best:
        return ""
    log(f"previous issue: {best[2]} -> {best[1][:140]}")
    return best[1]


def send_telegram(text):
    if not (TG_TOKEN and TG_CHAT):
        log("telegram: not configured, skipping")
        return False
    try:
        _http("POST", f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", body={
            "chat_id": TG_CHAT,
            "text": text[:4000],
            "disable_web_page_preview": True,
        }, retries=2, timeout=30)
        return True
    except Exception as e:  # never fail the job because a notification failed
        msg = str(e).replace(TG_TOKEN, "***")
        log("telegram send failed (non-fatal):", msg[:200])
        return False


# ---------------------------------------------------------------------- main

def main():
    if os.environ.get("TELEGRAM_TEST", "").strip().lower() in ("1", "true", "yes"):
        ok = send_telegram("✅ Principia Agéntica — editorial Telegram test (the daily draft job can reach this chat).")
        log("telegram test sent" if ok else "telegram test FAILED")
        return 0 if ok else 1
    if not NOTION_TOKEN:
        raise SystemExit("NOTION_TOKEN is not set")
    today = datetime.now(timezone.utc).date()
    target = next_tuesday(today)

    # PA Posts -> existing issues, used sparks, target dates
    posts = query_all(POSTS_DS)
    used_spark_ids = set()
    issues, taken_dates, existing = [], set(), []
    for pg in posts:
        p = pg.get("properties", {})
        st = pstatus(p.get("Status"))
        used_spark_ids.update(prelation(p.get("sparks")))
        iss = pnum(p.get("Issue"))
        if iss is not None and st != "Discarded":
            issues.append(int(iss))
        pubd = pdate(p.get("published_at"))
        d = parse_day(pubd)
        if d and st != "Discarded":
            taken_dates.add(d)
        existing.append((st, iss, pubd, ptext(p.get("Title"))))

    next_issue = (max(issues) + 1) if issues else 1
    # An upcoming (>= today) non-discarded issue already exists -> nothing to draft.
    upcoming = sorted(d for d in taken_dates if d >= today)
    if upcoming and not FORCE:
        log(f"nothing to do: upcoming issue already planned for {upcoming[0].isoformat()} (FORCE=1 to override)")
        return 0
    # Target the next Tuesday that is not already taken (advance week by week).
    while target in taken_dates:
        target += timedelta(days=7)

    # Spark Capture -> candidates
    sparks = [spark_from_page(p) for p in query_all(SPARKS_DS)]
    cutoff = today - timedelta(days=WINDOW_DAYS)
    cand = []
    for s in sparks:
        if s["id"] in used_spark_ids:
            continue
        if s["status"] not in ("Vibrating", "Forged"):
            continue
        if s["audience"] not in AUDIENCES:
            continue
        if not s["tags"]:
            continue
        cd = parse_day(s["captured"])
        if cd and cd < cutoff:
            continue
        cand.append(s)
    cand.sort(key=lambda s: s.get("captured") or "", reverse=True)
    cand = cand[:MAX_CANDIDATES]
    log(f"candidates: {len(cand)} (from {len(sparks)} sparks, {len(used_spark_ids)} already used by AAI)")
    if len(cand) < 3:
        send_telegram("📝 Principia Agéntica editorial: no hay suficientes Sparks nuevos para armar el número de esta semana.")
        return 0

    cand_lines = []
    for i, s in enumerate(cand):
        cand_lines.append(
            f"{i}. [{s['status']}{'/overflow' if not s['bridge'] else ''}] {s['name']}\n"
            f"   url: {s['url']}\n"
            f"   audience: {s['audience']} | tags: {', '.join(s['tags'])}\n"
            f"   summary: {s['summary'][:600]}\n"
            f"   why: {s['why'][:300]}"
        )
    cand_blob = "\n".join(cand_lines)

    plan_system = (
        "Be concise in your reasoning; the answer is short JSON. "
        "You are the editorial planner for Principia Agéntica, a weekly publication about the "
        "architecture, governance and verification of AI agents (audience: builders in "
        "production + small marketing-agency owners). You pick a weekly thesis and its anchors."
    )
    prev_promise = previous_promise(target)
    promise_block = ""
    if prev_promise:
        promise_block = (
            "PREVIOUS ISSUE PROMISE — the last issue closed with this 'Next week' line:\n"
            f'"{prev_promise}"\n'
            "Decide whether this week's candidates can honour that promise. If they can, build the "
            "issue around it and set follows_previous true. If not (the news does not support it, or "
            "another theme is clearly stronger), set follows_previous false and give a one-line "
            "divert_reason.\n\n"
        )
    plan_user = (
        "From the candidate news items below, pick this week's issue plan.\n"
        + promise_block
        + "Rules: exactly one theme word/claim (a contrarian reframe, not a topic), 3-4 deep dives "
        "(each clusters 1-3 related items) and 4-6 items for the short 'AI News This Week' links "
        "list. Do not reuse an item in two groups. Prefer items that support the thesis; overflow "
        "items (not selected elsewhere) are fair game.\n"
        "Return ONLY a JSON object with this shape (no prose):\n"
        '{"theme": "...", "title": "<a full thesis sentence>", '
        '"dives": [{"heading": "...", "items": [<index numbers>]}], "links": [<index numbers>], '
        '"follows_previous": true|false, "divert_reason": "<one line, only if false>"}\n\n'
        "CANDIDATES:\n" + cand_blob
    )
    plan_raw = llm(plan_system, plan_user, max_tokens=16000, temperature=0.5)
    try:
        plan = extract_json(plan_raw)
    except ValueError:
        log("plan_raw (first 800 chars):", plan_raw[:800])
        raise
    theme = str(plan.get("theme") or "").strip()
    title = str(plan.get("title") or "").strip()

    def gather(idx_list):
        out = []
        for idx in idx_list or []:
            try:
                out.append(cand[int(idx)])
            except (ValueError, TypeError, IndexError):
                pass
        return out

    dives = []
    used = []
    for d in plan.get("dives") or []:
        items = gather(d.get("items"))
        if items:
            dives.append({"heading": str(d.get("heading") or "").strip(), "items": items})
            used.extend(items)
    links = gather(plan.get("links"))
    if len(dives) < 2:
        raise RuntimeError(f"planner returned too few dives: {plan!r}")

    detail = []
    for dv in dives:
        detail.append(f"## DIVE: {dv['heading']}")
        for s in dv["items"]:
            detail.append(
                f"- {s['name']} | {s['url']} | {s['content_type']}\n"
                f"  summary: {s['summary']}\n"
                f"  why it matters: {s['why']}"
            )
    detail.append("\n## LINKS (AI News This Week)")
    for s in links:
        detail.append(f"- {s['name']} | {s['url']} | summary: {s['summary'][:300]}")
    material = "\n".join(detail)

    voice = (ROOT / "writer_prompt.md").read_text(encoding="utf-8")
    write_system = (
        "Be efficient in your reasoning; write the answer directly. "
        "You are the writer of Principia Agéntica. Follow the style guide below exactly. "
        "Write only from the supplied items; never invent numbers, benchmarks or quotes."
    )
    follows = bool(plan.get("follows_previous"))
    divert = str(plan.get("divert_reason") or "").strip()
    continuity = ""
    if prev_promise:
        if follows:
            continuity = (
                f'\n\nCONTINUITY: the last issue closed with the teaser "{prev_promise}". '
                "This issue DELIVERS on that promise — say so naturally (for example in the opening "
                "or the Summary: 'Last week I promised...'), and keep the thread.\n"
            )
        else:
            continuity = (
                f'\n\nCONTINUITY: the last issue closed with the teaser "{prev_promise}". '
                f"This issue DIVERGES from it ({divert or 'the week had stronger material'}). "
                "Do not pretend otherwise: acknowledge it briefly only if it reads naturally; "
                "otherwise ignore it.\n"
            )
    log(f"promise follows_previous={follows}" + (f" (divert: {divert[:100]})" if not follows and divert else ""))
    write_user = (
        voice
        + f"\n\nISSUE NUMBER: P{next_issue:02d}\n" + continuity
        + f"THESIS (theme): {theme}\n"
        f"WORKING TITLE: {title}\n\n"
        "MATERIAL (selected by the planner; use these as the anchors and links):\n"
        + material
        + "\n\nReturn ONLY a JSON object (no prose):\n"
        '{"title": "<final thesis title sentence>", "standfirst": "<the italic how-to-read line>", '
        '"markdown": "<full body markdown starting with the H1, following the structure in the guide>"}\n'
        "In markdown, use real source URLs for every link and end each deep dive with **The caveat:**."
    )
    draft_raw = llm(write_system, write_user, max_tokens=50000, temperature=0.6)
    try:
        draft = extract_json(draft_raw)
    except ValueError:
        log("draft_raw (first 800 chars):", draft_raw[:800])
        raise
    final_title = str(draft.get("title") or title).strip()
    standfirst = str(draft.get("standfirst") or "").strip()
    markdown = str(draft.get("markdown") or "").strip()
    if not markdown:
        raise RuntimeError("writer returned empty markdown")
    leaked = sum(len(INTERNAL_RE.findall(x)) for x in (markdown, final_title, standfirst))
    if leaked:
        markdown = strip_internal(markdown)
        final_title = strip_internal(final_title)
        standfirst = strip_internal(standfirst)
        log(f"WARN stripped {leaked} internal-name mention(s) from writer output")

    # normalise body: H1 + italic standfirst if missing
    if not markdown.lstrip().startswith("#"):
        markdown = f"# {final_title}\n\n*{standfirst}*\n\n{markdown}"

    spark_ids = []
    for s in used + links:
        if s["id"] not in spark_ids:
            spark_ids.append(s["id"])
    issue_tag = f"P{next_issue:02d}"
    row_title = f"{final_title} — {issue_tag}"

    # create the PA Posts row (Draft) with the draft as NATIVE Notion blocks,
    # via the markdown (Notion-flavored Markdown v2) create parameter
    md_doc = (
        f"Automated draft ({issue_tag}) — review, edit and mark Status=Approved when ready. "
        f"Theme: {theme}\n\n" + markdown
    )
    props = {
        "Title": {"title": [{"text": {"content": row_title}}]},
        "Type": {"select": {"name": "Weekly Article"}},
        "Status": {"status": {"name": "Draft"}},
        "Theme": {"rich_text": [{"text": {"content": theme}}]},
        "Slug": {"rich_text": [{"text": {"content": slugify(final_title)}}]},
        "Issue": {"number": next_issue},
        "published_at": {"date": {"start": target.isoformat()}},
    }
    if spark_ids:
        props["sparks"] = {"relation": [{"id": sid} for sid in spark_ids]}
    page = notion("POST", "/pages", {
        "parent": {"type": "data_source_id", "data_source_id": POSTS_DS},
        "properties": props,
        "markdown_version": "v2",
        "markdown": md_doc,
        "allow_async": True,
    })
    if page.get("object") == "async_task":
        page = poll_async(page)
    url = page.get("url") or f"https://www.notion.so/{page.get('id', '').replace('-', '')}"

    log(f"draft created: {row_title} ({target.isoformat()}) -> {url}")
    log(f"sparks used: {len(spark_ids)} | markdown chars: {len(markdown)}")

    sent = send_telegram(
        f"📝 Principia Agéntica — {issue_tag} draft ready ({target.isoformat()})\n\n"
        f"{final_title}\nTheme: {theme}\n"
        f"{len(dives)} deep dives · {len(links)} links · {len(markdown)} chars\n\n"
        f"Review: {url}"
    )
    log("telegram sent" if sent else "telegram NOT sent (draft is in PA Posts)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
