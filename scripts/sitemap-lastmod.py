#!/usr/bin/env python3
"""Regenerate sitemap.xml; lastmod = each page's WebPage dateModified.
Delegates to build-codes.py gen_sitemap so both stay in sync."""
import importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build_codes", ROOT / "scripts/build-codes.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
build.gen_sitemap()
print("sitemap.xml regenerated")
