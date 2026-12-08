#!/usr/bin/env python3
"""Refresh the Arabic month + year in titles, H1s and meta descriptions to the current month.
Run monthly (or whenever the month changes): python3 scripts/refresh-month.py
It rewrites patterns like «ديسمبر 2026» to the current Arabic month and year in the 9 pages."""
import re
from datetime import date
from pathlib import Path

MONTHS = ["يناير","فبراير","مارس","أبريل","مايو","يونيو","يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"]
today = date.today()
target = f"{MONTHS[today.month-1]} {today.year}"
pattern = re.compile("(" + "|".join(MONTHS) + r") \d{4}")
for f in Path(".").glob("*.html"):
    s = f.read_text(encoding="utf-8")
    s2 = pattern.sub(target, s)
    if s2 != s:
        f.write_text(s2, encoding="utf-8")
        print(f.name, "->", target)
print("done:", target)
