#!/usr/bin/env python3
"""Smoke-test a running muse-gateway.

Modes:
  health     GET /healthz
  chat       POST /v1/chat/completions (non-stream)
  tools      POST /v1/chat/completions with a read_file tool, 2-round loop
  anthropic  POST /v1/messages (Anthropic-compatible endpoint)
  all        health + chat + tools + anthropic

Examples:
  python verify.py --key-file ../muse-gateway/gateway-api-key.txt
  python verify.py --key <key> --mode chat
  python verify.py --key-file gateway-api-key.txt --mode tools --tool-file requirements.txt
"""
import argparse
import json
import sys
import time
from pathlib import Path

import requests


def read_key(args) -> str:
    if args.key:
        return args.key.strip()
    if args.key_file:
        return Path(args.key_file).read_text(encoding="utf-8").strip()
    raise SystemExit("need --key or --key-file")


def post_json(base, path, key, payload, timeout=300):
    t = time.time()
    r = requests.post(
        base + path,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=payload,
        timeout=timeout,
    )
    return r, time.time() - t


def test_health(base, key) -> bool:
    r = requests.get(base + "/healthz", headers={"Authorization": f"Bearer {key}"}, timeout=30)
    try:
        data = r.json()
    except Exception:
        data = {}
    ok = r.status_code == 200 and data.get("ok") is True
    print(f"[health] {'PASS' if ok else 'FAIL'} status={r.status_code} ok={data.get('ok')} noise={data.get('noise')}")
    if not ok:
        print("        ", r.text[:300])
    return ok


def test_chat(base, key) -> bool:
    r, dt = post_json(
        base, "/v1/chat/completions", key,
        {"model": "muse", "messages": [{"role": "user", "content": "Reply with exactly: OK"}]},
    )
    ok = r.status_code == 200
    text = ""
    if ok:
        try:
            text = r.json()["choices"][0]["message"].get("content") or ""
        except Exception:
            ok = False
    print(f"[chat] {'PASS' if ok else 'FAIL'} status={r.status_code} {dt:.1f}s reply={text[:80]!r}")
    if not ok:
        print("        ", r.text[:400])
    return ok


def test_tools(base, key, tool_file: str) -> bool:
    p = Path(tool_file)
    if not p.exists():
        print(f"[tools] SKIP file not found: {tool_file}")
        return True
    absolute = str(p.resolve())
    tools = [{
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file on the user's machine.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    }]
    messages = [{
        "role": "user",
        "content": f"Use the read_file tool to read {absolute}, then summarize what it contains.",
    }]
    r1, dt1 = post_json(base, "/v1/chat/completions", key,
                        {"model": "muse", "messages": messages, "tools": tools})
    if r1.status_code != 200:
        print(f"[tools] FAIL round1 status={r1.status_code} {r1.text[:400]}")
        return False
    d1 = r1.json()
    msg = d1["choices"][0]["message"]
    calls = msg.get("tool_calls") or []
    print(f"[tools] round1 status=200 {dt1:.1f}s tool_calls={len(calls)}")
    if not calls:
        print("[tools] FAIL: model did not call the tool")
        print("        ", (msg.get("content") or "")[:200])
        return False

    messages.append(msg)
    for tc in calls:
        fn = tc["function"]["name"]
        try:
            args = json.loads(tc["function"]["arguments"] or "{}")
        except Exception:
            args = {}
        print(f"         call {fn}({args})")
        if fn == "read_file" and args.get("path"):
            try:
                content = Path(args["path"]).read_text(encoding="utf-8", errors="replace")
            except Exception as exc:  # noqa: BLE001
                content = f"error reading {args['path']}: {exc}"
        else:
            content = "unsupported tool call"
        messages.append({"role": "tool", "tool_call_id": tc["id"], "content": content})

    r2, dt2 = post_json(base, "/v1/chat/completions", key,
                        {"model": "muse", "messages": messages, "tools": tools})
    if r2.status_code != 200:
        print(f"[tools] FAIL round2 status={r2.status_code} {r2.text[:400]}")
        return False
    d2 = r2.json()
    final = d2["choices"][0]["message"].get("content") or ""
    ok = len(final.strip()) > 0
    print(f"[tools] {'PASS' if ok else 'FAIL'} round2 {dt2:.1f}s final_len={len(final)}")
    if ok:
        print("        ", final.replace("\n", " ")[:200])
    return ok


def test_anthropic(base, key) -> bool:
    r = requests.post(
        base + "/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"},
        json={"model": "muse", "max_tokens": 64,
              "messages": [{"role": "user", "content": "Reply with exactly: OK"}]},
        timeout=300,
    )
    ok = r.status_code == 200
    text = ""
    if ok:
        try:
            text = "".join(c.get("text", "") for c in r.json().get("content", []))
        except Exception:
            ok = False
    print(f"[anthropic] {'PASS' if ok else 'FAIL'} status={r.status_code} reply={text[:80]!r}")
    if not ok:
        print("        ", r.text[:400])
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="http://127.0.0.1:18081")
    ap.add_argument("--key", help="gateway API key")
    ap.add_argument("--key-file", help="file containing the gateway API key (e.g. gateway-api-key.txt)")
    ap.add_argument("--mode", default="all", choices=["health", "chat", "tools", "anthropic", "all"])
    ap.add_argument("--tool-file", default="requirements.txt",
                    help="file the tools test asks the model to read (default: requirements.txt)")
    args = ap.parse_args()
    base = args.base_url.rstrip("/")
    key = read_key(args)

    results = {}
    if args.mode in ("health", "all"):
        results["health"] = test_health(base, key)
    if args.mode in ("chat", "all"):
        results["chat"] = test_chat(base, key)
    if args.mode in ("tools", "all"):
        results["tools"] = test_tools(base, key, args.tool_file)
    if args.mode in ("anthropic", "all"):
        results["anthropic"] = test_anthropic(base, key)

    print("---- summary ----")
    for k, v in results.items():
        print(f"  {k}: {'PASS' if v else 'FAIL'}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
