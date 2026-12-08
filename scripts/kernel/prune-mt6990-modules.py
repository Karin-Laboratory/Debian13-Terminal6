#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Emit a Kconfig fragment disabling baseline modules outside a checked allowlist."""
import argparse
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    parser.add_argument("allowlist", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    config = args.config.read_text().splitlines()
    allow = {
        line.strip()
        for line in args.allowlist.read_text().splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    active = {}
    for line in config:
        match = re.fullmatch(r"CONFIG_([A-Z0-9_]+)=(y|m)", line)
        if match:
            active[match.group(1)] = match.group(2)
    missing = sorted(symbol for symbol in allow if active.get(symbol) != "m")
    if missing:
        parser.error("allowlisted symbols must be modules in input config: " + ", ".join(missing))

    disabled = sorted(symbol for symbol, value in active.items() if value == "m" and symbol not in allow)
    output = [
        "# Generated from the recorded resolved config and module allowlist.",
        "# Kconfig may re-enable dependencies selected by an allowed module.",
        *(f"# CONFIG_{symbol} is not set" for symbol in disabled),
    ]
    args.output.write_text("\n".join(output) + "\n")
    print(f"disabled_modules={len(disabled)} kept_modules={len(allow)} output={args.output}")


if __name__ == "__main__":
    main()
