#!/usr/bin/env python3
"""Regenerate sitemap.xml with per-URL lastmod taken from the last commit that touched each page file.
Run inside a git checkout of the repo: python3 scripts/sitemap-lastmod.py"""
import subprocess
from pathlib import Path

PAGES = [("index.html", "/", "1.0"), ("noon-egypt.html", "/noon-egypt", "0.9"),
         ("noon-saudi.html", "/noon-saudi", "0.8"), ("noon-uae.html", "/noon-uae", "0.8"),
         ("noon-offers.html", "/noon-offers", "0.8"), ("defacto.html", "/defacto", "0.8"),
         ("namshi.html", "/namshi", "0.8"), ("sivvi.html", "/sivvi", "0.8"), ("mumzworld.html", "/mumzworld", "0.8"),
         ("code-not-working.html", "/code-not-working", "0.6")]

def lastmod(path):
    out = subprocess.run(["git", "log", "-1", "--format=%cI", "--", path], capture_output=True, text=True)
    return out.stdout.strip()

lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for f, path, pr in PAGES:
    lines.append(f'  <url><loc>https://noon-codes.com{path}</loc><lastmod>{lastmod(f)}</lastmod><priority>{pr}</priority></url>')
lines.append('</urlset>')
Path("sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("sitemap.xml regenerated")
