#!/usr/bin/env python3
"""Offline checks: the dashboard is generated from current sources, every /local/ file it names
exists, drawings stay paths-only, and crimson appears in the themes only as a lit-light colour."""
import pathlib
import re
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CRIMSON = "#9c2839"
LIT_KEYS = {"state-light-active-color", "state-light-on-color", "state-switch-active-color", "state-switch-on-color"}
failures = []

r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py"), "--check"], capture_output=True, text=True)
if r.returncode:
    failures.append(r.stderr.strip() or r.stdout.strip())

dash = (ROOT / "config" / "dashboards" / "house.yaml").read_text()
for url in sorted(set(re.findall(r"/local/([^\s'\"?<>]+)", dash))):
    if not (ROOT / "config" / "www" / url).exists():
        failures.append(f"dashboard names a missing file: /local/{url}")
for url in re.findall(r"url: /local/(\S+)", (ROOT / "config" / "configuration.snippet.yaml").read_text()):
    if not (ROOT / "config" / "www" / url).exists():
        failures.append(f"resource names a missing file: /local/{url}")

for svg in (ROOT / "config" / "www" / "bureau").glob("*/*/*.svg"):
    text = svg.read_text()
    for bad in ("<text", "<image", "filter", "<pattern", "<script"):
        if bad in text:
            failures.append(f"{svg.relative_to(ROOT)} contains {bad}")

themes = yaml.safe_load((ROOT / "config" / "themes" / "bureau.yaml").read_text())
for name, theme in themes.items():
    for key, value in theme.items():
        if str(value).lower() == CRIMSON and key not in LIT_KEYS:
            failures.append(f"theme {name}: crimson used for {key}, which is not a lit-light colour")

if failures:
    print("\n".join(failures))
    sys.exit(1)
print("all checks passed")
