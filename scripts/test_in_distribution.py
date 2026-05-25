#!/usr/bin/env python3
"""
In-distribution diagnostic test.

Pulls N random images from maldeb-dataset/{Benign,Malicious}, uploads each to
/api/upload-image (the diagnostic endpoint that skips the binary→image
conversion), and tabulates predictions vs ground truth.

Use this to confirm whether the 3-model ensemble actually works on
in-distribution data (it should — they were trained on it).

Usage:
  python scripts/test_in_distribution.py              # 5 of each class
  python scripts/test_in_distribution.py --n 10
  python scripts/test_in_distribution.py --backend https://reconware-backend...
"""
import argparse
import os
import random
import sys
from pathlib import Path

import pyotp
import requests

ROOT = Path(__file__).parent.parent
DATASET = ROOT / "maldeb-dataset"
ENV_FILE = ROOT / ".env"


def load_env() -> dict:
    env = {}
    if not ENV_FILE.exists():
        sys.exit(f"Missing .env at {ENV_FILE}")
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip()
    return env


def get_jwt(backend: str, env: dict) -> str:
    pw = env.get("BOT_PASSWORD", "")
    secret = env.get("BOT_TOTP_SECRET", "")
    if not pw or not secret:
        sys.exit("BOT_PASSWORD or BOT_TOTP_SECRET missing in .env")
    totp = pyotp.TOTP(secret).now()

    r1 = requests.post(
        f"{backend}/api/auth/credentials",
        json={"username": env.get("BOT_USERNAME", "admin"), "password": pw},
        timeout=10,
    )
    r1.raise_for_status()
    pre_auth = r1.json()["pre_auth_token"]

    r2 = requests.post(
        f"{backend}/api/auth/totp",
        json={"pre_auth_token": pre_auth, "totp_code": totp},
        timeout=10,
    )
    r2.raise_for_status()
    return r2.json()["token"]


def predict(backend: str, jwt: str, img_path: Path) -> dict:
    with open(img_path, "rb") as f:
        files = {"file": (img_path.name, f, "image/png")}
        r = requests.post(
            f"{backend}/api/upload-image",
            headers={"Authorization": f"Bearer {jwt}"},
            files=files,
            timeout=60,
        )
    r.raise_for_status()
    return r.json()


def print_row(img: Path, expected: str, result: dict) -> bool:
    verdict = result["verdict"]
    conf = result["confidence"] * 100
    scores = result["model_scores"]
    correct = verdict == expected
    mark = "✅" if correct else "❌"
    name = img.name[:24]
    print(
        f"  {mark} {name:<26} expected={expected:<10} got={verdict:<10} "
        f"conf={conf:5.1f}%   "
        f"CNN={scores['CustomCNN']*100:5.1f}%  "
        f"Eff={scores['EfficientNetB0']*100:5.1f}%  "
        f"Res={scores['ResNet50']*100:5.1f}%"
    )
    return correct


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=5, help="Samples per class")
    parser.add_argument("--backend", default="http://localhost:5001", help="Backend URL")
    parser.add_argument("--seed", type=int, default=None, help="Random seed (reproducible sampling)")
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    env = load_env()
    print(f"▸ Authenticating to {args.backend}...")
    jwt = get_jwt(args.backend, env)
    print("  ✓ JWT acquired\n")

    print("═" * 99)
    print(f"  In-distribution sanity check — {args.n} benign + {args.n} malicious")
    print("═" * 99)

    results = {"benign": [], "malicious": []}

    for class_name in ("benign", "malicious"):
        print(f"\n▸ {class_name.capitalize()} samples (expected: {class_name}):")
        folder = DATASET / class_name.capitalize()
        all_imgs = list(folder.glob("*.png"))
        sample = random.sample(all_imgs, args.n)
        for img in sample:
            try:
                result = predict(args.backend, jwt, img)
                ok = print_row(img, class_name, result)
                results[class_name].append(ok)
            except Exception as e:
                print(f"  ⚠ {img.name[:24]:<26} ERROR: {e}")
                results[class_name].append(False)

    # Aggregate
    print("\n" + "═" * 99)
    print("  Per-class accuracy:")
    for cls, oks in results.items():
        acc = (sum(oks) / len(oks) * 100) if oks else 0
        print(f"    {cls:<12} {sum(oks)}/{len(oks)} correct  ({acc:.1f}%)")
    total_ok = sum(results["benign"]) + sum(results["malicious"])
    total = len(results["benign"]) + len(results["malicious"])
    print(f"    {'overall':<12} {total_ok}/{total} correct  ({total_ok/total*100:.1f}%)")
    print("═" * 99)

    if results["benign"] and sum(results["benign"]) == 0:
        print("\n⚠ ALL benign samples misclassified as malicious — strong evidence")
        print("  that CustomCNN (or the ensemble) is degenerate, not just biased.")
    elif total_ok / total >= 0.8:
        print("\n✓ In-distribution accuracy is good (>=80%). Failures on Sysinternals")
        print("  are dataset distribution shift, not broken models.")


if __name__ == "__main__":
    main()
