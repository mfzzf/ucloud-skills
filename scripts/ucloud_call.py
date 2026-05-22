#!/usr/bin/env python3
"""ucloud_call.py — sign and invoke any UCloud OpenAPI.

Usage:
    ucloud_call.py <Action> [Key=Value ...] [options]
    ucloud_call.py --json <file|->                 # params from JSON
    ucloud_call.py --selftest                      # verify signing against published sample

Credentials come from $UCLOUD_PUBLIC_KEY / $UCLOUD_PRIVATE_KEY, or --public-key/--private-key.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request
from typing import Any, Mapping

PUBLIC_ENDPOINT = "https://api.ucloud.cn"
VPC_ENDPOINT    = "http://api.service.ucloud.cn"


def encode_value(v: Any) -> str:
    """Match UCloud's signing rules: bool -> true/false, float w/o frac -> int, no sci notation."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        if v.is_integer():
            return str(int(v))
        # avoid sci notation; rely on repr-style formatting
        s = format(v, "f").rstrip("0").rstrip(".")
        return s if s else "0"
    return str(v)


def sign(params: Mapping[str, Any], private_key: str) -> str:
    parts = "".join(f"{k}{encode_value(params[k])}" for k in sorted(params))
    return hashlib.sha1((parts + private_key).encode("utf-8")).hexdigest()


def build_url(endpoint: str, params: Mapping[str, Any], private_key: str) -> tuple[str, str]:
    signed = dict(params)
    signed["Signature"] = sign(signed, private_key)
    encoded = {k: encode_value(v) for k, v in signed.items()}
    return endpoint + "/?" + urllib.parse.urlencode(encoded, safe="@"), signed["Signature"]


def call(action: str, params: Mapping[str, Any], *,
         public_key: str, private_key: str,
         endpoint: str = PUBLIC_ENDPOINT,
         timeout: int = 30,
         dry_run: bool = False) -> dict:
    full = {"Action": action, "PublicKey": public_key, **params}
    url, sig = build_url(endpoint, full, private_key)
    if dry_run:
        return {"_dry_run": True, "url": url, "signature": sig}
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return {"_raw": body, "_status": resp.status}


# ---------- CLI ----------

def parse_kv_pairs(pairs: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in pairs:
        if "=" not in p:
            raise SystemExit(f"bad param '{p}' — expected Key=Value")
        k, v = p.split("=", 1)
        out[k] = v
    return out


def load_params_from_json(path: str) -> dict:
    src = sys.stdin if path == "-" else open(path, "r", encoding="utf-8")
    with src as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise SystemExit("--json must contain an object")
    return data


def selftest() -> int:
    # UCloud's published verification sample
    pub  = "ucloudsomeone@example.com1296235120854146120"
    priv = "46f09bb9fab4f12dfc160dae12273d5332b5debe"
    params = {
        "Action":    "DescribeUHostInstance",
        "Region":    "cn-bj2",
        "Limit":     10,
        "PublicKey": pub,
    }
    got = sign(params, priv)
    want = "cba5cf5ec4d4233d206b1b54951e3787350a642f"
    ok = got == want
    print(f"selftest: {'PASS' if ok else 'FAIL'}  got={got}  want={want}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Sign and call any UCloud OpenAPI.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  ucloud_call.py GetProjectList\n"
            "  ucloud_call.py ListUMInferAPIKey ProjectId=org-xxx Limit=100\n"
            "  ucloud_call.py --json req.json --endpoint http://api.service.ucloud.cn\n"
            "  ucloud_call.py --selftest\n"
        ),
    )
    ap.add_argument("action", nargs="?", help="UCloud Action name (e.g. ListUMInferAPIKey)")
    ap.add_argument("params", nargs="*", help="Key=Value pairs")
    ap.add_argument("--json", help="Read params (object) from JSON file or '-' for stdin")
    ap.add_argument("--public-key",  default=os.environ.get("UCLOUD_PUBLIC_KEY"))
    ap.add_argument("--private-key", default=os.environ.get("UCLOUD_PRIVATE_KEY"))
    ap.add_argument("--project-id",  default=os.environ.get("UCLOUD_PROJECT_ID"),
                    help="If set and 'ProjectId' not already passed, it'll be added.")
    ap.add_argument("--endpoint",    default=PUBLIC_ENDPOINT,
                    help=f"default: {PUBLIC_ENDPOINT}; VPC: {VPC_ENDPOINT}")
    ap.add_argument("--timeout",     type=int, default=30)
    ap.add_argument("--dry-run",     action="store_true",
                    help="Print the signed URL without sending the request.")
    ap.add_argument("--selftest",    action="store_true",
                    help="Verify the signing algorithm against UCloud's published sample.")
    ap.add_argument("--raw",         action="store_true",
                    help="Print response as-is (no pretty-print).")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if args.json:
        params = load_params_from_json(args.json)
        action = params.pop("Action", args.action)
    else:
        action = args.action
        params = parse_kv_pairs(args.params)

    if not action:
        ap.error("Action is required (positional or in --json payload)")
    if not args.public_key or not args.private_key:
        ap.error("PublicKey/PrivateKey required (env UCLOUD_PUBLIC_KEY/PRIVATE_KEY or flags)")

    if args.project_id and "ProjectId" not in params:
        params["ProjectId"] = args.project_id

    result = call(
        action, params,
        public_key=args.public_key, private_key=args.private_key,
        endpoint=args.endpoint, timeout=args.timeout, dry_run=args.dry_run,
    )
    if args.raw:
        print(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False))
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))

    if isinstance(result, dict) and isinstance(result.get("RetCode"), int) and result["RetCode"] != 0:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
