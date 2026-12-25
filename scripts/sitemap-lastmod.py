#!/usr/bin/env python3
"""Regenerate sitemap.xml with per-URL lastmod taken from the last commit that touched each page file.
Run inside a git checkout of the repo: python3 scripts/sitemap-lastmod.py"""
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

PAGES = [("index.html", "/", "1.0"), ("noon-egypt.html", "/noon-egypt", "0.9"),
         ("noon-saudi.html", "/noon-saudi", "0.8"), ("noon-uae.html", "/noon-uae", "0.8"),
         ("noon-offers.html", "/noon-offers", "0.8"), ("defacto.html", "/defacto", "0.8"),
         ("namshi.html", "/namshi", "0.8"), ("sivvi.html", "/sivvi", "0.8"), ("mumzworld.html", "/mumzworld", "0.8"),
         ("code-not-working.html", "/code-not-working", "0.6"),
         ("noon-egypt-first-order.html", "/noon-egypt-first-order", "0.9"),
         ("noon-egypt-today.html", "/noon-egypt-today", "0.9"),
         ("noon-first-order.html", "/noon-first-order", "0.8"),
         ("noon-today.html", "/noon-today", "0.9"),
         ("noon-cashback.html", "/noon-cashback", "0.8"),
         ("noon-existing-customers.html", "/noon-existing-customers", "0.7"),
         ("noon-saudi-first-order.html", "/noon-saudi-first-order", "0.8"),
         ("noon-uae-first-order.html", "/noon-uae-first-order", "0.8"),
         ("noon-no-minimum.html", "/noon-no-minimum", "0.7"),
         ("noon-installments.html", "/noon-installments", "0.7")]

def lastmod(path):
    # A page modified in the working tree (not yet committed) was changed
    # today, even though git log still shows its previous commit.
    dirty = subprocess.run(["git", "status", "--porcelain", "--", path],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        return datetime.now(ZoneInfo("Africa/Cairo")).date().isoformat()
    out = subprocess.run(["git", "log", "-1", "--format=%as", "--", path], capture_output=True, text=True)
    return out.stdout.strip()

lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for f, path, pr in PAGES:
    lines.append(f'  <url><loc>https://noon-codes.com{path}</loc><lastmod>{lastmod(f)}</lastmod><priority>{pr}</priority></url>')
lines.append('</urlset>')
Path("sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("sitemap.xml regenerated")
