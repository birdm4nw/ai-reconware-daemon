"""
VirusTotal threat-intelligence tool for the ReconWare deep-dive agent.

We use VT's public API v3 to query a file by its SHA-256 hash. This is a
read-only lookup that costs nothing if the file is already known to VT
(which it always is for well-known malware and signed Microsoft binaries
— two of the most common cases ReconWare cares about).

If the file is unknown to VT, we report that as a meaningful signal in
itself ("file not in VT database — likely novel or non-public sample")
rather than uploading it, to avoid leaking analyst-provided binaries
into VT's shared corpus.

Free-tier rate limits: 4 requests/min, 500/day, 15.5k/month — more than
enough for academic / demo use.

API docs: https://docs.virustotal.com/reference/files
"""
import hashlib
import os
from datetime import datetime, timezone
from typing import Optional

import requests

VT_API_BASE = "https://www.virustotal.com/api/v3"
TIMEOUT_SEC = 15


def _shorten_engines(per_engine: dict, top_n: int = 5) -> list:
    """Pick the top-N engines that flagged the sample as malicious/suspicious.

    Used so the UI can show a sample of vendors without dumping all ~70."""
    flagged = []
    for engine, result in per_engine.items():
        category = result.get("category", "")
        if category in ("malicious", "suspicious"):
            flagged.append({
                "engine": engine,
                "category": category,
                "result": result.get("result") or "—",
            })
    # Stable order by engine name
    flagged.sort(key=lambda e: e["engine"].lower())
    return flagged[:top_n]


def lookup_by_hash(sha256: str) -> dict:
    """Look up a file in VirusTotal by its SHA-256 hash.

    Returns a dict with shape:
        {
            "available": bool,
            "reason": str,             # only when not available
            "permalink": str,
            "stats": {                 # only when available
                "malicious": int,
                "suspicious": int,
                "harmless": int,
                "undetected": int,
                "timeout": int,
            },
            "total_engines": int,
            "detection_ratio": str,    # "47/72"
            "verdict": str,            # "malicious" | "suspicious" | "clean" | "unknown"
            "family": Optional[str],
            "first_seen": Optional[str],   # ISO-8601
            "last_analysis": Optional[str],
            "tags": [str],
            "top_flagged_engines": [...],
        }
    """
    api_key = os.environ.get("VIRUSTOTAL_API_KEY", "").strip()
    if not api_key:
        return {"available": False, "reason": "VIRUSTOTAL_API_KEY not configured"}

    if not sha256 or len(sha256) != 64:
        return {"available": False, "reason": f"invalid sha256: {sha256!r}"}

    permalink = f"https://www.virustotal.com/gui/file/{sha256}"

    try:
        resp = requests.get(
            f"{VT_API_BASE}/files/{sha256}",
            headers={"x-apikey": api_key},
            timeout=TIMEOUT_SEC,
        )
    except requests.RequestException as e:
        return {
            "available": False,
            "reason": f"network error: {e}",
            "permalink": permalink,
        }

    if resp.status_code == 404:
        return {
            "available": False,
            "reason": "file not in VirusTotal database (unknown or novel sample)",
            "permalink": permalink,
        }

    if resp.status_code == 401:
        return {"available": False, "reason": "VT API key invalid or unauthorized"}

    if resp.status_code == 429:
        return {
            "available": False,
            "reason": "VT rate limit exceeded — try again later",
            "permalink": permalink,
        }

    if resp.status_code != 200:
        return {
            "available": False,
            "reason": f"VT returned HTTP {resp.status_code}",
            "permalink": permalink,
        }

    attr = resp.json().get("data", {}).get("attributes", {})
    stats = attr.get("last_analysis_stats", {}) or {}
    per_engine = attr.get("last_analysis_results", {}) or {}

    malicious = int(stats.get("malicious", 0))
    suspicious = int(stats.get("suspicious", 0))
    harmless = int(stats.get("harmless", 0))
    undetected = int(stats.get("undetected", 0))
    timeout_engines = int(stats.get("timeout", 0))
    total_engines = malicious + suspicious + harmless + undetected + timeout_engines

    # Derive a coarse VT verdict
    if total_engines == 0:
        vt_verdict = "unknown"
    elif malicious >= 3:
        vt_verdict = "malicious"
    elif malicious + suspicious >= 1:
        vt_verdict = "suspicious"
    else:
        vt_verdict = "clean"

    threat_label = (attr.get("popular_threat_classification") or {}).get("suggested_threat_label")

    first_submit_ts = attr.get("first_submission_date")
    last_analysis_ts = attr.get("last_analysis_date")

    def _iso(ts: Optional[int]) -> Optional[str]:
        if not ts:
            return None
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
        except Exception:
            return None

    return {
        "available": True,
        "permalink": permalink,
        "stats": {
            "malicious": malicious,
            "suspicious": suspicious,
            "harmless": harmless,
            "undetected": undetected,
            "timeout": timeout_engines,
        },
        "total_engines": total_engines,
        "detection_ratio": f"{malicious}/{total_engines}" if total_engines else "0/0",
        "verdict": vt_verdict,
        "family": threat_label,
        "first_seen": _iso(first_submit_ts),
        "last_analysis": _iso(last_analysis_ts),
        "tags": attr.get("tags", []) or [],
        "top_flagged_engines": _shorten_engines(per_engine, top_n=5),
        "reputation": attr.get("reputation"),  # signed positive ratio (community)
    }


def lookup_file(path_or_bytes) -> dict:
    """Convenience wrapper — accepts a path or raw bytes, computes SHA-256,
    and calls lookup_by_hash."""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        data = bytes(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as f:
            data = f.read()
    sha = hashlib.sha256(data).hexdigest()
    result = lookup_by_hash(sha)
    result.setdefault("sha256", sha)
    return result


# CLI for quick manual testing:  python -m agent.tools.virustotal <sha256>
if __name__ == "__main__":
    import json
    import sys
    if len(sys.argv) < 2:
        print("Usage: python -m agent.tools.virustotal <sha256_or_path>")
        sys.exit(1)
    arg = sys.argv[1]
    if len(arg) == 64 and all(c in "0123456789abcdef" for c in arg.lower()):
        print(json.dumps(lookup_by_hash(arg.lower()), indent=2))
    else:
        print(json.dumps(lookup_file(arg), indent=2))
