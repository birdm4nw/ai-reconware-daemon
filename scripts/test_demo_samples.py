#!/usr/bin/env python3
"""
Test the controlled benign demo samples through the FULL upload pipeline
(binary → image → ML inference), just like the web UI does.

This validates that our self-compiled benign PEs are correctly classified
as benign — and surfaces the per-model scores so we know exactly what each
model thinks before the demo.

Usage:
  python scripts/test_demo_samples.py
"""
import hashlib
import sys
from pathlib import Path

import pyotp
import requests

ROOT = Path(__file__).parent.parent
ENV_FILE = ROOT / ".env"
SAMPLES_DIR = ROOT / "demo-samples"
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
    pre_auth = r1.json()["pre_auth_token"]
    r2 = requests.post(
        f"{BACKEND}/api/auth/totp",
        json={"pre_auth_token": pre_auth, "totp_code": totp},
        timeout=10,
    )
    r2.raise_for_status()
    return r2.json()["token"]


def upload_and_analyze(jwt: str, path: Path, expected: str):
    with open(path, "rb") as f:
        files = {"file": (path.name, f, "application/octet-stream")}
        data = {
            "provenance": "Self-compiled demo sample",
            "analyst_notes": "Cross-compiled with mingw-w64 from local C source",
        }
        r = requests.post(
            f"{BACKEND}/api/upload",
            headers={"Authorization": f"Bearer {jwt}"},
            files=files,
            data=data,
            timeout=60,
        )
    r.raise_for_status()
    file_id = r.json()["file_id"]

    r2 = requests.post(
        f"{BACKEND}/api/analyze/{file_id}",
        headers={"Authorization": f"Bearer {jwt}"},
        timeout=120,
    )
    r2.raise_for_status()
    analysis = r2.json()["analysis"]

    verdict = analysis["verdict"]
    conf = analysis["confidence"] * 100
    scores = analysis["model_scores"]
    correct = verdict == expected
    mark = "✅" if correct else "❌"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"\n  {mark} {path.name}")
    print(f"     SHA-256:  {sha}")
    print(f"     Size:     {path.stat().st_size:,} bytes")
    print(f"     Expected: {expected}")
    print(f"     Verdict:  {verdict.upper()}  (confidence {conf:.1f}%)")
    print(f"     CustomCNN={scores['CustomCNN']*100:5.1f}%  "
          f"EfficientNetB0={scores['EfficientNetB0']*100:5.1f}%  "
          f"ResNet50={scores['ResNet50']*100:5.1f}%")
    return correct


def main():
    env = load_env()
    print(f"▸ Authenticating to {BACKEND}...")
    jwt = get_jwt(env)
    print("  ✓ JWT acquired")

    print("\n" + "═" * 80)
    print("  Demo sample validation — self-compiled benign PE binaries")
    print("═" * 80)

    samples = [
        (SAMPLES_DIR / "hello_min.exe", "benign"),
        (SAMPLES_DIR / "calc_simple.exe", "benign"),
    ]
    results = []
    for path, expected in samples:
        if not path.exists():
            print(f"\n  ⚠ Missing: {path}")
            continue
        try:
            results.append(upload_and_analyze(jwt, path, expected))
        except Exception as e:
            print(f"\n  ❌ {path.name}: ERROR — {e}")
            results.append(False)

    print("\n" + "═" * 80)
    ok = sum(results)
    print(f"  Result: {ok}/{len(results)} samples classified as expected")
    if ok == len(results):
        print("  ✓ These samples are SAFE for the live demo.")
    else:
        print("  ⚠ At least one sample is misclassified — try larger / more complex binaries.")
    print("═" * 80)


if __name__ == "__main__":
    main()
