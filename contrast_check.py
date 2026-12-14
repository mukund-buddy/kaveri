#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Standalone contrast audit for Kaveri.

Reuses the exact palette and band definitions from build.py, so the audit can
never drift from what the build actually writes. Exit code 0 means every UI and
ANSI band is inside the calm-design contract; 1 means at least one violation.

Run:  python3 contrast_check.py
"""
from __future__ import annotations

import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build  # noqa: E402  (path set above)


def main() -> int:
    tokens = json.loads((HERE / "tokens.json").read_text(encoding="utf-8"))
    palette = build.palette(tokens)
    ansi = build.ansi_palette()

    print(f"Kaveri contrast audit — {tokens['name']} ({tokens['id']})")
    print(f"neutral hue {tokens['neutral_hue']}°, accent hue {tokens['accent_hue']}°")
    print()
    fails = build.check(palette, ansi)
    print()
    if fails:
        print(f"FAIL — {len(fails)} band(s) outside contract:")
        for failure in fails:
            print(f"  - {failure}")
        return 1

    print("PASS — all UI and ANSI bands are inside the contract.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
