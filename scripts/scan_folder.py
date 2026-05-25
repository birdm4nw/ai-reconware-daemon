#!/usr/bin/env python3
"""
Scan a folder of binaries through the local backend pipeline and report which
ones get classified as benign (useful for finding demo-safe samples in a folder
of out-of-distribution binaries like Sysinternals).

Usage:
  python scripts/scan_folder.py <folder>
  python scripts/scan_folder.py <folder> --limit 30 --sort size
  python scripts/scan_folder.py <folder> --stop-after-benign 5
"""
import argparse
import sys
from pathlib import Path

import pyotp
import requests

ROOT = Path(__file__).parent.parent
ENV_FILE = ROOT / ".env"
BACKEND = "http://localhost:5001"


def load_env() -> dict:
    env = {}
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip()
    return env


def get_jwt(env: dict) -> str:
    totp = pyotp.TOTP(env["BOT_TOTP_SECRET"]).now()
    r1 = requests.post(
        f"{BACKEND}/api/auth/credentials",
        json={"username": env["BOT_USERNAME"], "password": env["BOT_PASSWORD"]},
        timeout=10,
    )
    r1.raise_for_status()
    pre = r1.json()["pre_auth_token"]
    r2 = requests.post(
        f"{BACKEND}/api/auth/totp",
        json={"pre_auth_token": pre, "totp_code": totp},
        timeout=10,
    )
    r2.raise_for_status()
    return r2.json()["token"]


def analyze_one(jwt: str, path: Path) -> dict:
    with open(path, "rb") as f:
        files = {"file": (path.name, f, "application/octet-stream")}
        r = requests.post(
            f"{BACKEND}/api/upload",
            headers={"Authorization": f"Bearer {jwt}"},
            files=files,
            data={"provenance": "Sysinternals scan", "analyst_notes": "Batch test"},
            timeout=120,
        )
    r.raise_for_status()
    file_id = r.json()["file_id"]

    r2 = requests.post(
        f"{BACKEND}/api/analyze/{file_id}",
        headers={"Authorization": f"Bearer {jwt}"},
        timeout=180,
    )
    r2.raise_for_status()
    return r2.json()["analysis"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--limit", type=int, default=None, help="Max files to test")
    p.add_argument("--sort", choices=["size", "name"], default="size",
                   help="Sort order (default: smallest first — more likely benign)")
    p.add_argument("--stop-after-benign", type=int, default=None,
                   help="Stop once N benign samples have been found")
    p.add_argument("--ext", default=".exe", help="Only scan files with this extension")
    args = p.parse_args()

    if not args.folder.is_dir():
        sys.exit(f"Not a directory: {args.folder}")

    files = [f for f in args.folder.iterdir() if f.is_file() and f.suffix.lower() == args.ext.lower()]
    if args.sort == "size":
        files.sort(key=lambda f: f.stat().st_size)
    else:
        files.sort(key=lambda f: f.name.lower())
    if args.limit:
        files = files[: args.limit]

    print(f"▸ Authenticating to {BACKEND}...")
    jwt = get_jwt(load_env())
    print(f"  ✓ JWT acquired\n")

    print("═" * 100)
    print(f"  Scanning {len(files)} files from {args.folder} (sort={args.sort})")
    print("═" * 100)
    print(f"  {'Status':<7} {'File':<32} {'Size':>8}  {'Verdict':<10} {'Conf':>6}  CNN     Eff     Res")
    print("  " + "─" * 96)

    benign_hits = []
    malicious_hits = []
    errors = []

    for f in files:
        size_kb = f.stat().st_size / 1024
        try:
            a = analyze_one(jwt, f)
            verdict = a["verdict"]
            conf = a["confidence"] * 100
            s = a["model_scores"]
            cnn = s["CustomCNN"] * 100
            eff = s["EfficientNetB0"] * 100
            res = s["ResNet50"] * 100
            mark = "🟢" if verdict == "benign" else "🔴"
            print(f"  {mark}     {f.name[:32]:<32} {size_kb:>7.0f}K  {verdict:<10} "
                  f"{conf:5.1f}%  {cnn:5.1f}%  {eff:5.1f}%  {res:5.1f}%")
            if verdict == "benign":
                benign_hits.append((f, conf, s))
                if args.stop_after_benign and len(benign_hits) >= args.stop_after_benign:
                    print(f"\n  Reached --stop-after-benign={args.stop_after_benign}, halting scan.")
                    break
            else:
                malicious_hits.append((f, conf))
        except Exception as e:
            errors.append((f, str(e)))
            print(f"  ⚠     {f.name[:32]:<32} {size_kb:>7.0f}K  ERROR: {str(e)[:50]}")

    print("\n" + "═" * 100)
    print(f"  Summary: {len(benign_hits)} benign · {len(malicious_hits)} malicious · {len(errors)} errors")
    print("═" * 100)

    if benign_hits:
        print(f"\n  ✅ BENIGN samples (candidates for demo):\n")
        # Sort by confidence descending
        benign_hits.sort(key=lambda x: -x[1])
        for f, conf, s in benign_hits:
            print(f"     {f.name:<35} ({conf:5.1f}% conf — CNN={s['CustomCNN']*100:5.1f}%, "
                  f"Eff={s['EfficientNetB0']*100:5.1f}%, Res={s['ResNet50']*100:5.1f}%)")
            print(f"     {'→ ' + str(f):<35}")
    else:
        print("\n  No samples classified as benign in this batch.")


if __name__ == "__main__":
    main()
