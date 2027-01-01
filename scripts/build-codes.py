#!/usr/bin/env python3
"""Generate static code grids/tables/counters in every root *.html from codes.json.

Markers (content between them is replaced; running twice is idempotent):
  <!-- codes:grid store=X market=XX primary=CODE limit=6 -->...<!-- /codes -->
  <!-- codes:table store=X market=XX -->...<!-- /codes -->
  <!-- codes:count -->22<!-- /codes -->
  <!-- codes:verified -->24 ديسمبر 2026<!-- /codes -->

store: all | noon | noon-egypt | noon-ksa-uae | noon-gcc | defacto | namshi |
       mumzworld | sivvi (namshi codes) | stores (non-noon stores)
market: EG | SA | AE | SA,AE | all   (comma list allowed)
Optional attrs: primary=CODE (first/big card), limit=N (grid),
  variant=table-only|cards-only|home|all|noon|status (table),
  link=/path (grid "all codes" link; default #codes / #all / /noon-offers).
count/verified accept store=/market= to scope to a selection; bare = all codes.
Usage: python3 scripts/build-codes.py [file.html ...]   (default: all root html)
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODES = json.loads((ROOT / "codes.json").read_text(encoding="utf-8"))

MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
          "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

# store -> (accent, accent-ink, mark, logo, avatar letters)
STORE_STYLE = {
    "noon-egypt": ("#feee00", "#1c1c1c", "#1c1c1c", "/logos/noon.png", "نو"),
    "noon-ksa-uae": ("#feee00", "#1c1c1c", "#1c1c1c", "/logos/noon.png", "نو"),
    "noon-gcc": ("#feee00", "#1c1c1c", "#1c1c1c", "/logos/noon.png", "نو"),
    "defacto": ("#0f4c81", "#ffffff", "#0f4c81", "/logos/defacto.svg", "دي"),
    "namshi": ("#a3173a", "#ffffff", "#a3173a", "/logos/namshi.svg", "نم"),
    "mumzworld": ("#be3a6e", "#ffffff", "#be3a6e", "/logos/mumzworld.svg", "مم"),
}
STORE_NAME = {
    "noon-egypt": "نون مصر", "noon-ksa-uae": "نون السعودية والإمارات",
    "noon-gcc": "نون الخليج", "defacto": "ديفاكتو", "namshi": "نمشي",
    "mumzworld": "ممزورلد",
}
# (store, market) -> (button label, url)
STORE_LINKS = {
    ("noon", "EG"): ("اذهب إلى نون مصر", "https://www.noon.com/egypt-ar/"),
    ("noon", "SA"): ("اذهب إلى نون السعودية", "https://www.noon.com/saudi-ar/"),
    ("noon", "AE"): ("اذهب إلى نون الإمارات", "https://www.noon.com/uae-ar/"),
    ("defacto", "EG"): ("اذهب إلى ديفاكتو", "https://www.defacto.com.eg/"),
    ("namshi", "SA"): ("اذهب إلى نمشي السعودية", "https://www.namshi.com/saudi-ar/"),
    ("namshi", "AE"): ("اذهب إلى نمشي الإمارات", "https://www.namshi.com/uae-ar/"),
    ("mumzworld", "AE"): ("اذهب إلى ممزورلد", "https://www.mumzworld.com/ar"),
}
MARKET_NAME = {"EG": "مصر", "SA": "السعودية", "AE": "الإمارات"}
CUR = {  # market -> (singular, plural, short)
    "EG": ("جنيه", "جنيه", "ج.م"),
    "SA": ("ريال", "ريالات", "ريال"),
    "AE": ("درهم", "دراهم", "درهم"),
}


def esc(s):
    return html.escape(str(s), quote=True)


def ar_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


def parse_markets(attrs):
    raw = attrs.get("market", "all")
    if raw == "all":
        return None  # no market filter
    return [x for x in raw.split(",") if x]


def select(attrs):
    """Codes for a marker, primary first, then codes.json order."""
    if attrs.get("codes"):  # explicit balanced list, in given order
        by_code = {c["code"]: c for c in CODES}
        return [by_code[x] for x in attrs["codes"].split(",") if x in by_code]
    store = attrs.get("store", "all")
    markets = parse_markets(attrs)
    out = []
    for c in CODES:
        cs = c["store"]
        if store == "all":
            ok = True
        elif store == "noon":
            ok = cs.startswith("noon")
        elif store == "stores":
            ok = not cs.startswith("noon")
        elif store == "sivvi":
            ok = cs == "namshi"
        elif store == "noon-egypt":
            ok = cs.startswith("noon")  # market filter narrows to EG codes incl. ZV124
        else:
            ok = cs == store
        if ok and markets is not None:
            ok = bool(set(markets) & set(c.get("markets", {})))
        if ok:
            out.append(c)
    primary = attrs.get("primary")
    if primary:
        out.sort(key=lambda c: 0 if c["code"] == primary else 1)  # stable
    return out


def code_markets(c, attrs):
    """Markets of this code relevant to the marker (for terms/buttons)."""
    markets = parse_markets(attrs)
    have = list(c.get("markets", {}))
    if markets is None:
        return have
    return [m for m in have if m in markets] or have


def badge(c, attrs):
    ms = code_markets(c, attrs)
    if c["store"].startswith("noon"):
        return "نون " + " و".join(MARKET_NAME[m] for m in ms)
    if c["store"] == "defacto":
        return "ديفاكتو مصر"
    if c["store"] == "namshi":
        return "نمشي " + " و".join(MARKET_NAME[m] for m in ms)
    if c["store"] == "mumzworld":
        return "ممزورلد الإمارات"
    return STORE_NAME.get(c["store"], c["store"])


def discount_text(c, attrs):
    ms = code_markets(c, attrs)
    if c["store"] in ("defacto", "namshi", "mumzworld"):
        return c["discount"]
    m0 = c["markets"][ms[0]]
    if len(ms) == 1:
        return f"{m0['new_pct']}% حتى {m0['new_cap']} {CUR[ms[0]][2]}"
    curs = " / ".join(CUR[m][0] for m in ms)
    return f"{m0['new_pct']}% حتى {m0['new_cap']} {curs}"


def terms_text(c, attrs):
    ms = code_markets(c, attrs)
    if c["store"] in ("defacto", "namshi", "mumzworld") or len(ms) > 2:
        return c["terms"]
    if len(ms) == 2:  # SA+AE cashback wording
        m0 = c["markets"][ms[0]]
        return (f"خصم {m0['new_pct']}% حتى {m0['new_cap']} درهم / ريال للعميل الجديد، "
                f"و{m0['repeat_pct']}% حتى {m0['repeat_cap']} دراهم / ريالات للعميل المتكرر (كاش باك)")
    m = ms[0]
    d = c["markets"][m]
    sing, plur, _ = CUR[m]
    if m == "EG":
        return (f"خصم {d['new_pct']}% حتى {d['new_cap']} جنيه للطلبات الجديدة، "
                f"و{d['repeat_pct']}% حتى {d['repeat_cap']} جنيه للطلبات المتكررة (خصم فوري)")
    return (f"خصم {d['new_pct']}% حتى {d['new_cap']} {sing} للعميل الجديد، "
            f"و{d['repeat_pct']}% حتى {d['repeat_cap']} {plur} للعميل المتكرر (كاش باك)")


def scope_text(c, attrs):
    ms = code_markets(c, attrs)
    names = " و".join(MARKET_NAME[m] for m in ms)
    if c["store"].startswith("noon"):
        return "نون " + names
    return badge(c, attrs)


def store_buttons(c, attrs):
    family = "noon" if c["store"].startswith("noon") else c["store"]
    btns = []
    for m in code_markets(c, attrs):
        link = STORE_LINKS.get((family, m))
        if not link:
            continue
        label, url = link
        btns.append(
            f'<a class="btn btn-store" href="{url}" target="_blank" '
            f'rel="noopener noreferrer sponsored" '
            f'aria-label="{esc(label)} (يفتح في نافذة جديدة)">'
            f'<svg class="ic" width="20" height="20"><use href="#i-cart"/></svg>{esc(label)}</a>')
    return "".join(btns)


def copy_btn(c, label="نسخ"):
    return (f'<button class="btn-copy" type="button" data-code="{esc(c["code"])}">'
            f'{label}</button>')


def vstamp(c, prefix="آخر تحقق: "):
    return (f'<time class="ver vstamp" data-verified="{c["verified"]}" '
            f'datetime="{c["verified"]}"><svg class="ic" width="20" height="20">'
            f'<use href="#i-check"/></svg>{prefix}{ar_date(c["verified"])}</time>')


def card(c, attrs, extra_class=""):
    accent, ink, mark, logo, ava = STORE_STYLE[c["store"]]
    title = c["title"]
    if c["code"] not in title:
        title = f'{title} {c["code"]}'
    return (
        f'<article class="coupon{extra_class}" style="--accent:{accent};--accent-ink:{ink};--mark:{mark}">'
        f'<span class="logo-tile" style="--mark:{mark}"><span class="ava-mark" aria-hidden="true">{ava}</span>'
        f'<img src="{logo}" alt="شعار {esc(badge(c, attrs))}" width="44" height="44" loading="lazy" decoding="async" onerror="this.remove()" /></span>'
        f'<div class="c-body"><div class="c-meta"><span class="badge">{esc(badge(c, attrs))}</span>{vstamp(c)}{dates_line(c)}</div>'
        f'<div class="chip">{esc(discount_text(c, attrs))}</div>'
        f'<h3>{esc(title)}</h3>'
        f'<details class="terms"><summary>الشروط والتفاصيل</summary><p>{esc(terms_text(c, attrs))}</p></details></div>'
        f'<div class="c-actions"><div class="code-box"><span class="code" aria-label="الكود {esc(c["code"])}">{esc(c["code"])}</span>'
        f'{copy_btn(c)}</div>{store_buttons(c, attrs)}</div></article>')


def small_card(c, attrs):
    accent, ink, mark, logo, ava = STORE_STYLE[c["store"]]
    return (
        f'<article class="coupon code-grid-small" style="--accent:{accent};--accent-ink:{ink};--mark:{mark}">'
        f'<div class="c-body"><div class="c-meta"><span class="badge">{esc(badge(c, attrs))}</span>{dates_line(c)}</div>'
        f'<div class="chip">{esc(discount_text(c, attrs))}</div></div>'
        f'<div class="c-actions"><div class="code-box"><span class="code" aria-label="الكود {esc(c["code"])}">{esc(c["code"])}</span>'
        f'{copy_btn(c)}</div>{store_buttons(c, attrs)}</div></article>')


def render_grid(attrs, page_text):
    codes = select(attrs)
    limit = int(attrs.get("limit", "6"))
    codes = codes[:limit]
    if not codes:
        return ""
    parts = ['<div class="code-grid">', card(codes[0], attrs, " code-grid-primary")]
    parts += [small_card(c, attrs) for c in codes[1:]]
    parts.append("</div>")
    link = attrs.get("link")
    if not link:
        if 'id="codes"' in page_text:
            link = "#codes"
        elif 'id="all"' in page_text:
            link = "#all"
        else:
            link = "/noon-offers"
    parts.append(f'<p class="code-grid-more"><a href="{esc(link)}">كل الأكواد وشروطها</a></p>')
    return "".join(parts)


def table_rows(codes, attrs, variant):
    rows = []
    if variant == "status":  # sivvi: no sivvi code, namshi codes work instead
        latest = max(c["verified"] for c in codes)
        rows.append(
            '<tr><td class="mono" data-label="الكود">—</td>'
            '<td data-label="الخصم">لا يوجد كود سيفي موثق</td>'
            '<td data-label="الحالة">sivvi.com يحوّل إلى namshi.com</td>'
            f'<td data-label="آخر تحقق"><time class="vstamp" data-verified="{latest}" '
            f'datetime="{latest}">{ar_date(latest)}</time></td>'
            '<td data-label="نسخ">—</td></tr>')
    for c in codes:
        if variant == "home":
            accent, ink, mark, logo, ava = STORE_STYLE[c["store"]]
            rows.append(
                f'<tr style="--accent:{accent};--accent-ink:{ink}">'
                f'<td data-label="المتجر"><span class="store-cell">'
                f'<span class="logo-tile" style="--mark:{mark}"><span class="ava-mark" aria-hidden="true">{ava}</span>'
                f'<img src="{logo}" alt="شعار {esc(badge(c, attrs))}" width="44" height="44" loading="lazy" decoding="async" onerror="this.remove()" /></span>'
                f'<span><b>{esc(badge(c, attrs))}</b>'
                f'<time class="vstamp" data-verified="{c["verified"]}" datetime="{c["verified"]}">آخر تحقق: {ar_date(c["verified"])}</time>{dates_line(c)}</span></span></td>'
                f'<td class="mono" data-label="الكود">{esc(c["code"])}</td>'
                f'<td data-label="الخصم"><span class="chip">{esc(discount_text(c, attrs))}</span></td>'
                f'<td data-label="نسخ">{copy_btn(c)}</td>'
                f'<td data-label="الشروط"><details class="terms"><summary>الشروط</summary>'
                f'<p>{esc(terms_text(c, attrs))}</p>{store_buttons(c, attrs)}</details></td></tr>')
        elif variant == "all":
            rows.append(
                f'<tr><td data-label="المتجر">{esc(badge(c, attrs))}</td>'
                f'<td data-label="الكود"><span class="code">{esc(c["code"])}</span></td>'
                f'<td data-label="الخصم">{esc(terms_text(c, attrs))}</td>'
                f'<td data-label="الدولة">{" و".join(MARKET_NAME[m] for m in code_markets(c, attrs))}</td>'
                f'<td data-label="آخر تحقق"><time class="vstamp" data-verified="{c["verified"]}" '
                f'datetime="{c["verified"]}">{ar_date(c["verified"])}</time>{dates_line(c)}</td>'
                f'<td data-label="نسخ">{copy_btn(c, "نسخ الكود")}</td></tr>')
        elif variant == "noon":
            rows.append(
                f'<tr><td class="mono">{esc(c["code"])}</td>'
                f'<td>{esc(terms_text(c, attrs))}</td>'
                f'<td>{esc(scope_text(c, attrs))}</td>'
                f'<td>{ar_date(c["verified"])}{dates_line(c)}</td>'
                f'<td>{copy_btn(c, "نسخ الكود")}</td></tr>')
        else:  # default / table-only / status
            rows.append(
                f'<tr><td class="mono" data-label="الكود">{esc(c["code"])}</td>'
                f'<td data-label="الخصم">{esc(terms_text(c, attrs))}</td>'
                f'<td data-label="الشروط">يعمل في {esc(badge(c, attrs))}</td>'
                f'<td data-label="آخر تحقق"><time class="vstamp" data-verified="{c["verified"]}" '
                f'datetime="{c["verified"]}">{ar_date(c["verified"])}</time>{dates_line(c)}</td>'
                f'<td data-label="نسخ">{copy_btn(c, "نسخ الكود")}</td></tr>')
    return "".join(rows)


HEADS = {
    "home": "<tr><th>المتجر</th><th>الكود</th><th>الخصم</th><th>نسخ</th><th>الشروط</th></tr>",
    "all": "<tr><th>المتجر</th><th>الكود</th><th>الخصم</th><th>الدولة</th><th>آخر تحقق</th><th>نسخ</th></tr>",
    "noon": "<tr><th>الكود</th><th>الخصم</th><th>النطاق</th><th>آخر تحقق</th><th>نسخ</th></tr>",
    "status": "<tr><th>الكود</th><th>الخصم</th><th>الحالة</th><th>آخر تحقق</th><th>نسخ</th></tr>",
}
DEFAULT_HEAD = "<tr><th>الكود</th><th>الخصم</th><th>الشروط</th><th>آخر تحقق</th><th>نسخ</th></tr>"


def render_table(attrs, page_text):
    codes = select(attrs)
    variant = attrs.get("variant", "default")
    if variant == "cards-only":
        return '<div class="cards">' + "".join(card(c, attrs) for c in codes) + "</div>"
    head = HEADS.get(variant, DEFAULT_HEAD)
    tbody_id = ' id="cards"' if variant == "home" else ""
    table = (f'<div class="table-wrap dup-table"><table class="codes-table">'
             f'<thead>{head}</thead><tbody{tbody_id}>'
             f'{table_rows(codes, attrs, variant)}</tbody></table></div>')
    if variant in ("table-only", "home", "all", "noon"):
        return table
    cards = '<div class="cards">' + "".join(card(c, attrs) for c in codes) + "</div>"
    return table + cards


MARKER_RE = re.compile(
    r"<!--\s*codes:(grid|table|count|verified)\b([^>]*)-->.*?<!--\s*/codes(?::\1)?\s*-->",
    re.S)


def strip_jsonld_comments(text):
    """Template markers must never leak into JSON-LD text: inside a
    ld+json script, replace each marker pair with its generated body
    (comments removed, value kept) so schema text matches visible text."""
    def clean(m):
        inner = re.sub(r"<!--\s*codes:(?:grid|table|count|verified)\b[^>]*-->(.*?)<!--\s*/codes\s*-->",
                       r"\1", m.group(1), flags=re.S)
        inner = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
        # The strip consumes the marker, so re-sync the total-count phrase
        # in schema text from codes.json on every build.
        inner = re.sub(r"(أكواد كود تشيك الـ)\d+", r"\g<1>" + str(len(CODES)), inner)
        return m.group(0).replace(m.group(1), inner)
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>',
                  clean, text, flags=re.S)


def process(text, fname=None):
    def repl(m):
        kind, raw_attrs = m.group(1), m.group(2)
        attrs = dict(re.findall(r'(\w+)=([^\s]+)', raw_attrs))
        if kind == "grid":
            body = render_grid(attrs, text)
        elif kind == "table":
            body = render_table(attrs, text)
        elif kind == "count":
            body = str(len(select(attrs))) if attrs else str(len(CODES))
        else:  # verified
            sel = select(attrs) if attrs else CODES
            body = ar_date(max(c["verified"] for c in sel))
        open_tag = f"<!-- codes:{kind}{raw_attrs.rstrip()} -->"
        return f"{open_tag}{body}<!-- /codes:{kind} -->"
    # Replace markers first so counts/dates inside JSON-LD regenerate,
    # then strip the HTML comments from ld+json keeping the fresh value.
    return fix_verified_dates(
        fix_page_meta(strip_jsonld_comments(MARKER_RE.sub(repl, text)), fname))


# Historical regions whose dates are records, never verified-date stamps:
# the /changes entry list and the /noon-offers weekly changelog.
PROTECTED_RE = re.compile(
    r"<!-- changes:list -->.*?<!-- /changes:list -->"
    r'|<h2 id="changelog">.*?</ul>', re.S)
AR_DATE_RE = r"\d{1,2} (?:" + "|".join(MONTHS) + r") \d{4}"


def fix_verified_dates(text):
    """Hand-written verified-date stamps outside generated markers
    (quick answers, FAQ text, footers) track codes.json: any Arabic
    date in an «آخر تحقق»/«موثقة» context becomes the latest verified
    date. Historical regions, datePublished, listed_since («مدرج
    منذ») and month-only titles («ديسمبر 2026») never match."""
    latest_ar = ar_date(latest_verified())
    stash = []

    def protect(m):
        stash.append(m.group(0))
        return f"\x00{len(stash) - 1}\x00"

    text = PROTECTED_RE.sub(protect, text)
    text = re.sub(r"((?:آخر تحقق|موثقة)[^<>\n]{0,40}?)(" + AR_DATE_RE + r")",
                  lambda m: m.group(1) + latest_ar, text)
    for i, region in enumerate(stash):
        text = text.replace(f"\x00{i}\x00", region)
    return text


def fix_text_files():
    """ISO verified dates in machine/doc files track codes.json."""
    latest = latest_verified()
    for name in ("llms.txt", "README.md", "auth.md", "openapi.json"):
        p = ROOT / name
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8")
        t = re.sub(r"((?:آخر تحقق|last verified on)[^0-9\n]{0,30})\d{4}-\d{2}-\d{2}",
                   r"\g<1>" + latest, t)
        if name == "openapi.json":  # verified-field example
            t = re.sub(r'("verified"\s*:\s*\{[^}]*"example"\s*:\s*")\d{4}-\d{2}-\d{2}"',
                       r"\g<1>" + latest + '"', t)
        p.write_text(t, encoding="utf-8")


def main(argv):
    files = [Path(a) for a in argv] or sorted(ROOT.glob("*.html"))
    changed = []
    for f in files:
        if f.name == "404.html":
            continue
        text = f.read_text(encoding="utf-8")
        new = process(text, f.name)
        if new != text:
            f.write_text(new, encoding="utf-8")
            changed.append(f.name)
    gen_artifacts()
    print("build-codes: updated " + (", ".join(changed) if changed else "nothing (already up to date)"))
    return 0



# --- AI-citation artifacts (sitemap/md/feed/llms-full/changes) ---
from email.utils import format_datetime
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import subprocess
import xml.sax.saxutils as _sx

PAGES = [  # file, path, priority, datePublished (first publication, fixed)
    ("index.html", "/", "1.0", "2026-11-19"),
    ("noon-egypt.html", "/noon-egypt", "0.9", "2026-11-26"),
    ("noon-saudi.html", "/noon-saudi", "0.8", "2026-11-26"),
    ("noon-uae.html", "/noon-uae", "0.8", "2026-11-26"),
    ("noon-offers.html", "/noon-offers", "0.8", "2026-11-26"),
    ("defacto.html", "/defacto", "0.8", "2026-11-28"),
    ("namshi.html", "/namshi", "0.8", "2026-11-28"),
    ("sivvi.html", "/sivvi", "0.8", "2026-12-07"),
    ("mumzworld.html", "/mumzworld", "0.8", "2026-12-07"),
    ("code-not-working.html", "/code-not-working", "0.6", "2026-12-21"),
    ("noon-egypt-first-order.html", "/noon-egypt-first-order", "0.9", "2026-12-25"),
    ("noon-egypt-today.html", "/noon-egypt-today", "0.9", "2026-12-25"),
    ("noon-first-order.html", "/noon-first-order", "0.8", "2026-12-25"),
    ("noon-today.html", "/noon-today", "0.9", "2026-12-25"),
    ("noon-cashback.html", "/noon-cashback", "0.8", "2026-12-25"),
    ("noon-existing-customers.html", "/noon-existing-customers", "0.7", "2026-12-25"),
    ("noon-saudi-first-order.html", "/noon-saudi-first-order", "0.8", "2026-12-25"),
    ("noon-uae-first-order.html", "/noon-uae-first-order", "0.8", "2026-12-25"),
    ("noon-no-minimum.html", "/noon-no-minimum", "0.7", "2026-12-25"),
    ("noon-installments.html", "/noon-installments", "0.7", "2026-12-25"),
    ("changes.html", "/changes", "0.5", "2026-12-31"),
    ("how-we-check.html", "/how-we-check", "0.5", "2026-12-31"),
]
PAGE_BY_FILE = {p[0]: p for p in PAGES}
STORE_PAGE = {"noon-egypt": "/noon-egypt", "noon-ksa-uae": "/noon-saudi",
              "noon-gcc": "/noon-uae", "defacto": "/defacto",
              "namshi": "/namshi", "mumzworld": "/mumzworld"}


def latest_verified():
    return max(c["verified"] for c in CODES)


def dates_line(c):
    listed = c.get("listed_since") or "غير معروف"
    listed_ar = ar_date(listed) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(listed)) else listed
    return f'<span class="code-dates">مدرج منذ: {listed_ar}</span>'


def fix_page_meta(text, fname):
    """datePublished fixed from manifest, dateModified = latest verified,
    publishingPrinciples in Organization, footer links. Idempotent."""
    page = PAGE_BY_FILE.get(fname)
    if page:
        text = re.sub(r'("datePublished"\s*:\s*")[^"]+"',
                      r"\g<1>" + page[3] + '"', text)
        text = re.sub(r'("dateModified"\s*:\s*")[^"]+"',
                      r"\g<1>" + latest_verified() + '"', text)
        if '"dateModified"' not in text:  # WebPage node without it
            text = re.sub(r'("datePublished"\s*:\s*"[^"]+")',
                          r'\1, "dateModified": "' + latest_verified() + '"', text, count=1)
    if "publishingPrinciples" not in text:
        text = re.sub(r'("@type"\s*:\s*"Organization"\s*,)',
                      r'\1 "publishingPrinciples": "https://noon-codes.com/how-we-check",',
                      text, count=1)
    if '<li><a href="/how-we-check">' not in text:
        text = re.sub(r'(<li><a href="/?#faq">الأسئلة الشائعة</a></li>)</ul>',
                      r'\1<li><a href="/how-we-check">إزاي بنتحقق من الأكواد</a></li>'
                      r'<li><a href="/changes">سجل التغييرات</a></li></ul>', text, count=1)
    return text


def snapshot():
    return {c["code"]: {k: c.get(k) for k in
            ("store", "title", "description", "discount", "terms", "featured", "markets", "verified")}
            for c in CODES}


def commit_date():
    """Date (Africa/Cairo) of the git HEAD commit, for non-verification
    change entries. Falls back to the latest verified date outside a
    git checkout, never to the script-run date."""
    try:
        ts = subprocess.run(["git", "log", "-1", "--format=%ct"], cwd=ROOT,
                            capture_output=True, text=True, timeout=10)
        if ts.returncode == 0 and ts.stdout.strip():
            return datetime.fromtimestamp(int(ts.stdout.strip()),
                                          ZoneInfo("Africa/Cairo")).date().isoformat()
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return latest_verified()


def update_changes():
    p = ROOT / "changes.json"
    data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"entries": [], "snapshot": {}}
    old, new = data.get("snapshot", {}), snapshot()
    cdate = commit_date()
    for code in sorted(set(new) - set(old)):
        if old:  # first seed is backfilled by hand from git, not auto-added
            data["entries"].append({"date": cdate, "type": "code-added", "code": code,
                                    "detail": f"اتضاف كود {code}"})
    for code in sorted(set(old) - set(new)):
        data["entries"].append({"date": cdate, "type": "code-removed", "code": code,
                                "detail": f"اتشال كود {code}"})
    for code in sorted(set(old) & set(new)):
        o = {k: v for k, v in old[code].items() if k != "verified"}
        n = {k: v for k, v in new[code].items() if k != "verified"}
        if o != n:
            data["entries"].append({"date": cdate, "type": "terms-changed", "code": code,
                                    "detail": f"اتغيرت شروط كود {code}: {new[code]['terms']}"})
    advanced = [c["code"] for c in CODES
                if old.get(c["code"], {}).get("verified")
                and c["verified"] > old[c["code"]]["verified"]]
    if advanced:
        names = "كلها" if len(advanced) == len(CODES) else " و".join(advanced)
        data["entries"].append({"date": latest_verified(), "type": "daily-verification",
                                "code": None,
                                "detail": f"تحقق يومي: الأكواد {names} اتأكدت"})
    data["snapshot"] = new
    data["entries"].sort(key=lambda e: e["date"], reverse=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    items = "".join(
        f'<li><time datetime="{e["date"]}">{ar_date(e["date"])}</time> — {esc(e["detail"])}</li>'
        for e in data["entries"])
    cp = ROOT / "changes.html"
    if cp.exists():
        t = cp.read_text(encoding="utf-8")
        t = re.sub(r"(<!-- changes:list -->).*?(<!-- /changes:list -->)",
                   r"\g<1><ul>" + items + r"</ul>\g<2>", t, flags=re.S)
        cp.write_text(t, encoding="utf-8")
    return data


def gen_sitemap():
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for f, path, pr, _pub in PAGES:
        text = (ROOT / f).read_text(encoding="utf-8")
        m = re.search(r'"dateModified"\s*:\s*"([^"]+)"', text)
        lastmod = m.group(1) if m else latest_verified()
        lines.append(f'  <url><loc>https://noon-codes.com{path}</loc>'
                     f'<lastmod>{lastmod}</lastmod><priority>{pr}</priority></url>')
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def gen_llms_full():
    out = ["# كود تشيك — كل الأكواد الفعّالة وشروطها", "",
           f"آخر تحقق: {latest_verified()}",
           f"عدد الأكواد: {len(CODES)}",
           "الموقع: https://noon-codes.com/",
           "البيانات (JSON): https://noon-codes.com/codes.json",
           "سجل التغييرات: https://noon-codes.com/changes",
           "طريقة التحقق: https://noon-codes.com/how-we-check", ""]
    for c in CODES:
        countries = "، ".join(MARKET_NAME[m] for m in c.get("markets", {}))
        out += [f"## {c['code']} — {STORE_NAME.get(c['store'], c['store'])}",
                f"- الكود: {c['code']}",
                f"- المتجر: {STORE_NAME.get(c['store'], c['store'])}",
                f"- البلد: {countries}",
                f"- الخصم: {c['discount']}",
                f"- الشروط: {c['terms']}",
                f"- مدرج منذ: {c.get('listed_since') or 'غير معروف'}",
                f"- مؤكد في: {c['verified']}",
                f"- صفحة الكود: https://noon-codes.com{STORE_PAGE.get(c['store'], '/noon-offers')}",
                ""]
    (ROOT / "llms-full.txt").write_text("\n".join(out), encoding="utf-8")


def gen_feed():
    items = []
    for c in CODES:
        dt = datetime.fromisoformat(c["verified"]).replace(tzinfo=timezone.utc)
        link = "https://noon-codes.com" + STORE_PAGE.get(c["store"], "/noon-offers")
        items.append(
            "  <item>\n"
            f"    <title>{_sx.escape(c['title'])}</title>\n"
            f"    <link>{link}</link>\n"
            f'    <guid isPermaLink="false">{c["code"]}-{c["verified"]}</guid>\n'
            f"    <pubDate>{format_datetime(dt)}</pubDate>\n"
            f"    <description>{_sx.escape(c['description'])} — الشروط: {_sx.escape(c['terms'])}"
            f" — مؤكد في {c['verified']}</description>\n  </item>")
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0"><channel>\n'
            "  <title>كود تشيك — آخر الأكواد المؤكدة</title>\n"
            "  <link>https://noon-codes.com/</link>\n"
            "  <description>أكواد خصم نون وديفاكتو ونمشي وممزورلد مع تاريخ آخر تحقق لكل كود</description>\n"
            "  <language>ar</language>\n" + "\n".join(items) + "\n</channel></rss>\n")
    (ROOT / "feed.xml").write_text(feed, encoding="utf-8")


def _text_of(htmlfrag):
    t = re.sub(r"<script.*?</script>", " ", htmlfrag, flags=re.S)
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def gen_md():
    by_code = {c["code"]: c for c in CODES}
    for fname, path, _pr, pub in PAGES:
        text = (ROOT / fname).read_text(encoding="utf-8")
        title = _text_of(re.search(r"<title>(.*?)</title>", text, re.S).group(1))
        h1 = _text_of(re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S).group(1))
        lead_m = re.search(r'<p class="lead">(.*?)</p>', text, re.S)
        out = [f"# {h1}", "", f"العنوان: {title}",
               f"الرابط: https://noon-codes.com{path}",
               f"تاريخ النشر: {pub}",
               f"آخر تعديل: {latest_verified()}", ""]
        if lead_m:
            out += [_text_of(lead_m.group(1)), ""]
        seen = []
        for code in re.findall(r'data-code="([A-Z0-9]+)"', text):
            if code in by_code and code not in seen:
                seen.append(code)
        if seen:
            out += ["## الأكواد في الصفحة", "",
                    "| الكود | المتجر | البلد | الخصم | الشروط | مدرج منذ | مؤكد في |",
                    "| --- | --- | --- | --- | --- | --- | --- |"]
            for code in seen:
                c = by_code[code]
                countries = " و".join(MARKET_NAME[m] for m in c.get("markets", {}))
                out.append(f"| `{code}` | {STORE_NAME.get(c['store'], c['store'])} | {countries} "
                           f"| {c['discount']} | {c['terms']} | {c.get('listed_since') or 'غير معروف'} "
                           f"| {c['verified']} |")
            out.append("")
        faqs = []
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            nodes = data.get("@graph", [data])
            for node in nodes:
                if node.get("@type") == "FAQPage":
                    for q in node.get("mainEntity", []):
                        faqs.append((q.get("name", ""), q.get("acceptedAnswer", {}).get("text", "")))
        if faqs:
            out += ["## الأسئلة الشائعة", ""]
            for q, a in faqs:
                out += [f"### {q}", "", a, ""]
        if fname == "index.html":
            out += ["## روابط", "",
                    f"عدد الأكواد: {len(CODES)}",
                    "- البيانات (JSON): https://noon-codes.com/codes.json",
                    "- أكواد ديفاكتو: https://noon-codes.com/defacto",
                    "- أكواد نمشي: https://noon-codes.com/namshi",
                    "- أكواد سيفي: https://noon-codes.com/sivvi",
                    "- فيسبوك: https://www.facebook.com/codecheck.eg",
                    "- انستجرام: https://www.instagram.com/codecheck.eg",
                    "- تيك توك: https://www.tiktok.com/@noon.eg.c",
                    "- X: https://x.com/nooncodegy",
                    "- تيليجرام: https://t.me/+5mHsisvzLKs3OGU0",
                    "- واتساب: https://wa.me/201203184772", ""]
        md_name = "index.md" if fname == "index.html" else fname.replace(".html", ".md")
        (ROOT / md_name).write_text("\n".join(out), encoding="utf-8")


def gen_artifacts():
    fix_text_files()
    update_changes()
    gen_sitemap()
    gen_llms_full()
    gen_feed()
    gen_md()
    llms = ROOT / "llms.txt"
    t = llms.read_text(encoding="utf-8")
    for line in ["- [كل الأكواد وشروطها نصيًا](https://noon-codes.com/llms-full.txt)",
                 "- [خلاصة RSS](https://noon-codes.com/feed.xml)",
                 "- [سجل التغييرات](https://noon-codes.com/changes)",
                 "- [طريقة التحقق من الأكواد](https://noon-codes.com/how-we-check)"]:
        url = re.search(r"\((https://[^)]+)\)", line).group(1)
        if url not in t:
            t = t.rstrip() + "\n" + line + "\n"
    llms.write_text(t, encoding="utf-8")

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
