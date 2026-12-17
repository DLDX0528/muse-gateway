#!/usr/bin/env python3
"""Add a "Muse Gateway" model provider to a DeepSeek Harness (DSH) desktop profile.

What it edits (with backups):
  <profile-dir>/cordis.patch.yml
      llm-pi-ai.config.providers.muse = {
          displayName: Muse Gateway, apiKeyEnv: MUSE_GATEWAY_API_KEY,
          api: openai-completions, baseURL: <base-url>, models: [muse]
      }
  <profile-dir>/../../.credentials.yaml   (i.e. ~/.dsh/.credentials.yaml)
      refs.MUSE_GATEWAY_API_KEY = <gateway api key>

It is idempotent: existing entries are left alone. The result is validated with
PyYAML when available; on validation failure the original files are restored.

Typical usage (from the muse-gateway repo directory after the gateway has been
started once, so gateway-api-key.txt exists):

  python tools\\add_dsh_provider.py --key-file gateway-api-key.txt

Then refresh/restart DSH, open Settings -> Models, pick "Muse Gateway" -> "Muse".
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

DEFAULT_PROVIDER = "muse"
DEFAULT_MODEL = "muse"
CRED_NAME = "MUSE_GATEWAY_API_KEY"
DEFAULT_BASE_URL = "http://127.0.0.1:18081/v1"


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def has_entry(lines, start, end, key):
    pat = key + ":"
    return any(l.strip().startswith(pat) or l.strip() == key + ":" for l in lines[start:end])


def insert_provider(text: str, provider_id: str, model_id: str, base_url: str):
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if l.strip() == "- id: llm-pi-ai":
            break
    else:
        raise SystemExit("error: 'llm-pi-ai' plugin block not found in cordis.patch.yml")

    j = None
    for k in range(i + 1, len(lines)):
        if lines[k].strip() == "providers:":
            j = k
            break
    if j is None:
        raise SystemExit("error: 'providers:' not found under llm-pi-ai in cordis.patch.yml")

    pindent = indent_of(lines[j])
    k = j + 1
    while k < len(lines) and (lines[k].strip() == "" or indent_of(lines[k]) > pindent):
        k += 1

    if has_entry(lines, j + 1, k, provider_id):
        return text, False, f"provider '{provider_id}' already present in cordis.patch.yml (skipped)"

    insert_at = k
    while insert_at - 1 > j and lines[insert_at - 1].strip() == "":
        insert_at -= 1

    ind = " " * (pindent + 2)
    block = [
        f"{ind}{provider_id}:",
        f"{ind}  displayName: Muse Gateway",
        f"{ind}  apiKeyEnv: {CRED_NAME}",
        f"{ind}  api: openai-completions",
        f"{ind}  baseURL: {base_url}",
        f"{ind}  models:",
        f"{ind}    - id: {model_id}",
        f"{ind}      name: Muse",
    ]
    new_lines = lines[:insert_at] + block + lines[insert_at:]
    return "\n".join(new_lines) + "\n", True, f"added provider '{provider_id}' to cordis.patch.yml"


def insert_credential(text: str, name: str, value: str):
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if l.strip() == "refs:":
            break
    else:
        raise SystemExit("error: 'refs:' not found in credentials file")

    refs_indent = indent_of(lines[i])

    # locate first non-empty line after 'refs:'
    k = i + 1
    while k < len(lines) and lines[k].strip() == "":
        k += 1
    if k >= len(lines):
        new_lines = lines + ["  " + name + ": " + value]
        return "\n".join(new_lines) + "\n", True, f"added ref '{name}' (empty refs block)"

    first = lines[k]
    if first.strip().startswith("{"):
        # flow-style map: '{' ... '}'
        open_idx = k
        close_idx = None
        for m in range(open_idx, len(lines)):
            if "}" in lines[m]:
                close_idx = m
                break
        if close_idx is None:
            raise SystemExit("error: could not find the closing '}' of the refs map")
        if close_idx == open_idx:
            raise SystemExit("error: single-line refs map; edit the file manually")
        block = lines[open_idx:close_idx + 1]
        if has_entry(block, 0, len(block), name):
            return text, False, f"ref '{name}' already present in credentials (skipped)"
        # last non-empty entry line before closing brace
        prev = close_idx - 1
        while prev > open_idx and lines[prev].strip() == "":
            prev -= 1
        if prev > open_idx and not lines[prev].rstrip().endswith(","):
            lines[prev] = lines[prev].rstrip() + ","
        entry_indent = " " * (indent_of(lines[prev]) if prev > open_idx else refs_indent + 2)
        lines.insert(close_idx, f"{entry_indent}{name}: {value}")
        return "\n".join(lines) + "\n", True, f"added ref '{name}' to credentials"

    # block-style map
    if has_entry(lines, k, len(lines), name):
        return text, False, f"ref '{name}' already present in credentials (skipped)"
    end = k
    while end < len(lines) and (lines[end].strip() == "" or indent_of(lines[end]) > refs_indent):
        end += 1
    insert_at = end
    while insert_at - 1 >= k and lines[insert_at - 1].strip() == "":
        insert_at -= 1
    entry_indent = " " * (indent_of(lines[k]) if lines[k].strip() else refs_indent + 2)
    lines.insert(insert_at, f"{entry_indent}{name}: {value}")
    return "\n".join(lines) + "\n", True, f"added ref '{name}' to credentials"


def validate_yaml(path: Path, text: str, label: str):
    try:
        import yaml  # type: ignore
    except ImportError:
        print(f"note: PyYAML not installed, skipping YAML validation of {label}")
        return True
    try:
        yaml.safe_load(text)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"error: edited {label} is not valid YAML: {exc}", file=sys.stderr)
        return False


def backup(path: Path) -> Path:
    dst = path.with_name(path.name + ".bak-muse-" + time.strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(path, dst)
    return dst


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--profile-dir", default=str(Path.home() / ".dsh" / "profiles" / "desktop"),
                    help="DSH desktop profile directory (default: ~/.dsh/profiles/desktop)")
    ap.add_argument("--credentials", default=None,
                    help="credentials yaml (default: <profile-dir>/../../.credentials.yaml)")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--provider-id", default=DEFAULT_PROVIDER)
    ap.add_argument("--model-id", default=DEFAULT_MODEL)
    ap.add_argument("--key", help="gateway API key (else --key-file or ./gateway-api-key.txt)")
    ap.add_argument("--key-file", help="file holding the gateway API key")
    args = ap.parse_args()

    profile_dir = Path(args.profile_dir).expanduser().resolve()
    patch_path = profile_dir / "cordis.patch.yml"
    cred_path = Path(args.credentials).expanduser().resolve() if args.credentials else (profile_dir.parent.parent / ".credentials.yaml")

    if not patch_path.exists():
        print(f"error: not found: {patch_path}", file=sys.stderr)
        return 1
    if not cred_path.exists():
        print(f"error: not found: {cred_path}", file=sys.stderr)
        return 1

    if args.key:
        key = args.key.strip()
    else:
        kf = Path(args.key_file) if args.key_file else Path.cwd() / "gateway-api-key.txt"
        if not kf.exists():
            print(f"error: key file not found: {kf} (pass --key or --key-file)", file=sys.stderr)
            return 1
        key = kf.read_text(encoding="utf-8").strip()
    if not key:
        print("error: empty API key", file=sys.stderr)
        return 1

    old_patch = patch_path.read_text(encoding="utf-8-sig")
    old_cred = cred_path.read_text(encoding="utf-8-sig")
    new_patch, patch_changed, patch_msg = insert_provider(old_patch, args.provider_id, args.model_id, args.base_url)
    new_cred, cred_changed, cred_msg = insert_credential(old_cred, CRED_NAME, key)

    print(patch_msg)
    print(cred_msg)

    if not patch_changed and not cred_changed:
        print("nothing to do")
        return 0

    if patch_changed and not validate_yaml(patch_path, new_patch, "cordis.patch.yml"):
        return 1
    if cred_changed and not validate_yaml(cred_path, new_cred, ".credentials.yaml"):
        return 1

    if patch_changed:
        b = backup(patch_path)
        print(f"backup: {b}")
        patch_path.write_text(new_patch, encoding="utf-8", newline="\n")
    if cred_changed:
        b = backup(cred_path)
        print(f"backup: {b}")
        cred_path.write_text(new_cred, encoding="utf-8", newline="\n")

    print("done. Next: refresh (Ctrl+R) or restart DSH, then Settings -> Models -> Muse Gateway -> Muse.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
