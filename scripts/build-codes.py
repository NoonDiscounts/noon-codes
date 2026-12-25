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
        f'<div class="c-body"><div class="c-meta"><span class="badge">{esc(badge(c, attrs))}</span>{vstamp(c)}</div>'
        f'<div class="chip">{esc(discount_text(c, attrs))}</div>'
        f'<h3>{esc(title)}</h3>'
        f'<details class="terms"><summary>الشروط والتفاصيل</summary><p>{esc(terms_text(c, attrs))}</p></details></div>'
        f'<div class="c-actions"><div class="code-box"><span class="code" aria-label="الكود {esc(c["code"])}">{esc(c["code"])}</span>'
        f'{copy_btn(c)}</div>{store_buttons(c, attrs)}</div></article>')


def small_card(c, attrs):
    accent, ink, mark, logo, ava = STORE_STYLE[c["store"]]
    return (
        f'<article class="coupon code-grid-small" style="--accent:{accent};--accent-ink:{ink};--mark:{mark}">'
        f'<div class="c-body"><div class="c-meta"><span class="badge">{esc(badge(c, attrs))}</span></div>'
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
                f'<time class="vstamp" data-verified="{c["verified"]}" datetime="{c["verified"]}">آخر تحقق: {ar_date(c["verified"])}</time></span></span></td>'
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
                f'datetime="{c["verified"]}">{ar_date(c["verified"])}</time></td>'
                f'<td data-label="نسخ">{copy_btn(c, "نسخ الكود")}</td></tr>')
        elif variant == "noon":
            rows.append(
                f'<tr><td class="mono">{esc(c["code"])}</td>'
                f'<td>{esc(terms_text(c, attrs))}</td>'
                f'<td>{esc(scope_text(c, attrs))}</td>'
                f'<td>{ar_date(c["verified"])}</td>'
                f'<td>{copy_btn(c, "نسخ الكود")}</td></tr>')
        else:  # default / table-only / status
            rows.append(
                f'<tr><td class="mono" data-label="الكود">{esc(c["code"])}</td>'
                f'<td data-label="الخصم">{esc(terms_text(c, attrs))}</td>'
                f'<td data-label="الشروط">يعمل في {esc(badge(c, attrs))}</td>'
                f'<td data-label="آخر تحقق"><time class="vstamp" data-verified="{c["verified"]}" '
                f'datetime="{c["verified"]}">{ar_date(c["verified"])}</time></td>'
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


def process(text):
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
    return strip_jsonld_comments(MARKER_RE.sub(repl, text))


def main(argv):
    files = [Path(a) for a in argv] or sorted(ROOT.glob("*.html"))
    changed = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        if "codes:" not in text:
            continue
        new = process(text)
        if new != text:
            f.write_text(new, encoding="utf-8")
            changed.append(f.name)
    print("build-codes: updated " + (", ".join(changed) if changed else "nothing (already up to date)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
