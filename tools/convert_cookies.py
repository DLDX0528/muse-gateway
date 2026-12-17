#!/usr/bin/env python3
"""Convert a browser-exported Netscape cookies.txt into the format muse-gateway expects.

Why this is needed:
  muse-gateway's load_cookies() skips every line that starts with '#'. Browser
  extensions mark HttpOnly cookies by prefixing the domain with '#HttpOnly_'
  (e.g. '#HttpOnly_.muse.ai<TAB>TRUE<TAB>/<TAB>...'). Left as-is, those lines
  are dropped and the critical session cookies (hatch_sess, hatch_vml, ...)
  never reach the gateway. This script strips the prefix, keeps only
  muse-related hosts, and writes a clean Netscape cookie file.

Usage:
  python convert_cookies.py <exported_cookies.txt> [output.txt]

  output defaults to cookies-muse.txt in the current directory.
"""
import argparse
import sys
from pathlib import Path


def keep_domain(host: str) -> bool:
    h = host.lstrip(".")
    return h.endswith("muse.ai") or h.endswith("meta.com") or "hatch" in h


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("input", help="cookies.txt exported from the browser (Netscape format)")
    ap.add_argument(
        "output",
        nargs="?",
        default="cookies-muse.txt",
        help="output file (default: cookies-muse.txt)",
    )
    args = ap.parse_args()

    src = Path(args.input)
    if not src.exists():
        print(f"error: input not found: {src}", file=sys.stderr)
        return 1

    out_lines = []
    for raw in src.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#HttpOnly_"):
            line = line[len("#HttpOnly_"):]
        elif line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 7:
            print(f"skip malformed line: {line[:60]!r}", file=sys.stderr)
            continue
        if not keep_domain(parts[0]):
            continue
        out_lines.append(line)

    if not out_lines:
        print("error: no muse.ai / meta.ai cookies found in input", file=sys.stderr)
        return 1

    Path(args.output).write_text(
        "# Netscape HTTP Cookie File\n" + "\n".join(out_lines) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {len(out_lines)} cookies -> {args.output}")
    for l in out_lines:
        p = l.split("\t")
        print(f"  {p[0]:28s} {p[5]:32s} len={len(p[6])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
