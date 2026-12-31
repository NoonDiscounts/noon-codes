#!/usr/bin/env python3
"""Verify generated code content against codes.json.

Checks: every code visible (data-code) on its pages, no stale "15 codes"
count, no old verified date, quick-answer blocks present right after the H1,
ZWR cap, installment sentence, store-button URLs/rel, internal links to the
intent pages, sitemap/_routes coverage, and that build-codes.py output is
current (idempotent). Exit 1 listing every failure.
Usage: python3 scripts/check-codes.py
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODES = json.loads((ROOT / "codes.json").read_text(encoding="utf-8"))
BY_CODE = {c["code"]: c for c in CODES}
FAIL = []


def check(cond, msg):
    if not cond:
        FAIL.append(msg)


def read(name):
    p = ROOT / name
    return p.read_text(encoding="utf-8") if p.exists() else None


def noon_codes(market):
    return [c["code"] for c in CODES
            if c["store"].startswith("noon") and market in c.get("markets", {})]


ALL = [c["code"] for c in CODES]
EXPECTED = {
    "index.html": ALL,
    "noon-offers.html": ALL,
    "noon-egypt.html": noon_codes("EG"),
    "noon-saudi.html": noon_codes("SA"),
    "noon-uae.html": noon_codes("AE"),
    "defacto.html": ["D67", "D32"],
    "namshi.html": ["ACC20", "ERR30"],
    "mumzworld.html": ["PSE298"],
    "sivvi.html": ["ACC20", "ERR30"],
}
QUICK_ANSWER_PAGES = ["index.html", "noon-egypt.html", "noon-saudi.html",
                      "noon-uae.html", "defacto.html", "namshi.html", "mumzworld.html"]
NEW_PAGES = ["noon-egypt-first-order", "noon-egypt-today", "noon-first-order",
             "noon-today", "noon-cashback", "noon-existing-customers",
             "noon-saudi-first-order", "noon-uae-first-order",
             "noon-no-minimum", "noon-installments"]
ALLOWED_STORE_URLS = {
    "https://www.noon.com/egypt-ar/", "https://www.noon.com/saudi-ar/",
    "https://www.noon.com/uae-ar/", "https://www.defacto.com.eg/",
    "https://www.namshi.com/saudi-ar/", "https://www.namshi.com/uae-ar/",
    "https://www.mumzworld.com/ar",
}
APPROVED_INSTALLMENT = ("الكود بيتحسب الأول على السلة، وبعدين الباقي بيتقسم "
                        "على التقسيط، في مصر والسعودية والإمارات")
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
          "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

# --- codes.json facts ---
featured = [c["code"] for c in CODES if c.get("featured")]
check(featured == ["ZWR"], f"featured must be [ZWR], got {featured}")
zwr = BY_CODE.get("ZWR", {})
check(zwr.get("markets", {}).get("EG", {}).get("new_cap") == 150,
      "ZWR EG new_cap must be 150")
check("150" in zwr.get("terms", "") and "150" in zwr.get("description", ""),
      "ZWR terms/description must mention 150")
check(list(BY_CODE.get("PSE298", {}).get("markets", {})) == ["AE"],
      "PSE298 must be AE-only")
latest = max(c["verified"] for c in CODES)
y, m, d = latest.split("-")
latest_ar = f"{int(d)} {MONTHS[int(m) - 1]} {y}"

# --- per-page visibility + buttons + dates ---
html_files = sorted(p.name for p in ROOT.glob("*.html"))
all_html = ""
for name in html_files:
    text = read(name)
    all_html += text
    for code in EXPECTED.get(name, []):
        check(f'data-code="{code}"' in text, f"{name}: code {code} not visible (no data-code)")
    for href, rel in re.findall(r'class="btn btn-store" href="([^"]+)"[^>]*rel="([^"]*)"', text):
        check(href in ALLOWED_STORE_URLS or href.startswith("#"),
              f"{name}: store button URL not allowed: {href}")
        check("sponsored" in rel and "noopener" in rel,
              f"{name}: store button rel missing sponsored/noopener: {rel}")
    for dv in re.findall(r'data-verified="([^"]+)"', text):
        check(dv == latest, f"{name}: old verified date {dv} (latest {latest})")
    for ar in re.findall(r'آخر تحقق:?\s*(\d{1,2} \S+ \d{4})', text):
        check(ar == latest_ar, f"{name}: old verified date '{ar}' (latest '{latest_ar}')")
    check(not re.search(r'(ZWR(?::|</b>:|", "description": ")\s*خصم 10% حتى 50|كلها بخصم 10% حتى 50 جنيه)', text),
          f"{name}: stale ZWR cap claim (حتى 50)")
    check(not re.search(r'(لا تُجمع|لا يُجمع|مش بتتجمع)[^<.]{0,60}(ولا مع التقسيط|ولا تقسيط|مع التقسيط ولا)', text),
          f"{name}: stale installment non-stacking claim")

# --- ItemList schema covers the same codes (append-only) ---
for name, expected in EXPECTED.items():
    text = read(name) or ""
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            FAIL.append(f"{name}: invalid JSON-LD")
            continue
        if data.get("@type") == "ItemList":
            names = " ".join(i.get("item", {}).get("name", "")
                             for i in data.get("itemListElement", []))
            for code in expected:
                check(code in names, f"{name}: ItemList missing {code}")

# --- quick-answer blocks right after H1 ---
for name in QUICK_ANSWER_PAGES:
    text = read(name) or ""
    check(re.search(r'</h1>\s*<h2 id="quick-answer">.*?</h2>\s*<p class="lead">',
                    text, re.S) is not None,
          f"{name}: quick-answer block missing or not first after H1")
index = read("index.html") or ""
for qa in ("quick-answer-saudi", "quick-answer-uae"):
    check(f'id="{qa}"' in index, f"index.html: #{qa} missing")
check('id="codes-text"' not in index, "index.html: #codes-text must be removed")
check('id="codes"' in index and 'id="noon-table"' in index,
      "index.html: #codes / #noon-table must stay")
# Egypt table must include all 10 incl. ZV124; homepage table all 22
check(len(noon_codes("EG")) == 10, f"Egypt noon codes must be 10, got {len(noon_codes('EG'))}")

# --- installment sentence present where required ---
for name in ["index.html", "noon-egypt.html", "noon-saudi.html", "noon-uae.html",
             "defacto.html", "code-not-working.html"]:
    check(APPROVED_INSTALLMENT in (read(name) or ""),
          f"{name}: approved installment sentence missing")

# --- no stale 15-as-count anywhere (legit 15 درهم / position 15 untouched) ---
count15 = re.compile(r'(\b15\s*كود|الـ15\b|الخمسة عشر|15 codes|إجمالي 15|عدد الأكواد 15|\(15\))')
for name in html_files + ["llms.txt", "index.md", "README.md", "openapi.json",
                          "auth.md", "app.js", "tool.js"]:
    text = read(name)
    if text is None:
        continue
    m = count15.search(text)
    check(m is None, f"{name}: stale 15-as-count: {m.group(0) if m else ''}")
check("الأكواد السبعة" not in (read("noon-egypt.html") or ""),
      "noon-egypt.html: stale seven-codes count")

# --- bot-facing files list every code + latest date ---
for name in ["llms.txt", "index.md", "README.md"]:
    text = read(name) or ""
    for code in ALL:
        check(re.search(rf'(?<![A-Z0-9]){code}(?![A-Z0-9])', text) is not None,
              f"{name}: code {code} missing")
    check(latest in text, f"{name}: verified date {latest} missing")
check("22 codes" in (read("openapi.json") or ""), "openapi.json: count must be 22")

# --- internal links to intent pages + sitemap/routes ---
for slug in NEW_PAGES:
    check(f'href="/{slug}"' in all_html, f"no internal link to /{slug}")
sitemap = read("sitemap.xml") or ""
for slug in NEW_PAGES:
    check(f"https://noon-codes.com/{slug}" in sitemap, f"sitemap.xml: /{slug} missing")
routes = json.loads(read("_routes.json") or "{}")
for slug in NEW_PAGES + ["code-not-working"]:
    check(f"/{slug}" in routes.get("include", []), f"_routes.json: /{slug} missing")

# --- generated content is current (build idempotent) ---
spec = importlib.util.spec_from_file_location("build_codes", ROOT / "scripts/build-codes.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
for name in html_files:
    if name == "404.html":
        continue
    text = read(name)
    check(build.process(text, name) == text,
          f"{name}: generated content stale; run scripts/build-codes.py")

# --- AI-citation artifacts ---
import xml.etree.ElementTree as ET
for fname, path, _pr, pub in build.PAGES:
    text = read(fname) or ""
    check(re.search(rf'"datePublished"\s*:\s*"{pub}"', text) is not None,
          f"{fname}: datePublished must be fixed {pub}")
    check(re.search(rf'"dateModified"\s*:\s*"{latest}"', text) is not None,
          f"{fname}: dateModified must be {latest}")
    check("publishingPrinciples" in text and "https://noon-codes.com/how-we-check" in text,
          f"{fname}: publishingPrinciples missing")
    check('href="/how-we-check"' in text and 'href="/changes"' in text,
          f"{fname}: footer links missing")
    md = "index.md" if fname == "index.html" else fname.replace(".html", ".md")
    check(read(md) is not None and latest in (read(md) or ""), f"{md}: missing/stale")
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        try:
            json.loads(block)
        except json.JSONDecodeError:
            FAIL.append(f"{fname}: invalid JSON-LD")
check(len(build.PAGES) == 22, "must be 22 pages")
sm = ET.fromstring(sitemap)
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
urls = sm.findall("s:url", ns)
check(len(urls) == 22, f"sitemap must have 22 urls, got {len(urls)}")
for u in urls:
    check(u.findtext("s:lastmod", namespaces=ns) == latest,
          "sitemap lastmod must equal dateModified")
robots = read("robots.txt") or ""
for agent in ("meta-webindexer", "meta-externalfetcher"):
    check(f"User-agent: {agent}\nAllow: /" in robots, f"robots: {agent} allow missing")
check("User-agent: meta-externalagent\n\nDisallow: /" in robots,
      "robots: meta-externalagent disallow must stay")
feed = ET.fromstring(read("feed.xml") or "<rss/>")
items = feed.findall("./channel/item")
check(len(items) == len(CODES), f"feed items {len(items)} != codes {len(CODES)}")
llms_full = read("llms-full.txt") or ""
for code in ALL:
    check(code in llms_full, f"llms-full.txt: {code} missing")
check(latest in llms_full, "llms-full.txt: verified date missing")
changes = json.loads(read("changes.json") or "{}")
check(bool(changes.get("entries")) and set(changes.get("snapshot", {})) == set(ALL),
      "changes.json: entries/snapshot incomplete")
for c in CODES:
    check(bool(c.get("listed_since")), f"{c['code']}: listed_since missing")
check("مدرج منذ" in all_html and "مؤكد في" not in all_html, "listed-since line missing or confirmed-in duplicated")
for name in ("changes.html", "how-we-check.html"):
    text = read(name) or ""
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
    desc = re.search(r'name="description" content="([^"]+)"', text).group(1)
    check(len(title) <= 60, f"{name}: title >60")
    check(len(desc) < 160, f"{name}: meta description >=160")

if FAIL:
    print(f"check-codes: {len(FAIL)} failure(s)")
    for f in FAIL:
        print(" -", f)
    sys.exit(1)
print(f"check-codes: OK ({len(CODES)} codes, latest verified {latest}, "
      f"{len(html_files)} html files)")
