"""Extract printable strings from a binary file."""
import re
import math
from collections import Counter


MIN_LENGTH = 4
SUSPICIOUS_PATTERNS = [
    r"https?://",
    r"cmd\.exe", r"powershell", r"wscript", r"cscript",
    r"HKEY_", r"RegCreateKey", r"RegSetValue",
    r"CreateProcess", r"VirtualAlloc", r"WriteProcessMemory",
    r"WinExec", r"ShellExecute",
    r"socket", r"connect", r"recv", r"send",
    r"base64", r"decrypt", r"encrypt",
    r"mimikatz", r"lsass", r"SAM",
    r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",  # IP addresses
]

_SUSPICIOUS_RE = re.compile("|".join(SUSPICIOUS_PATTERNS), re.IGNORECASE)


def extract_strings(file_bytes: bytes, min_length: int = MIN_LENGTH) -> list[str]:
    """Extract ASCII printable strings from raw bytes."""
    pattern = re.compile(rb"[\x20-\x7E]{" + str(min_length).encode() + rb",}")
    matches = pattern.findall(file_bytes)
    return [m.decode("ascii", errors="ignore") for m in matches]


def filter_suspicious(strings: list[str]) -> list[str]:
    return [s for s in strings if _SUSPICIOUS_RE.search(s)]


def compute_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    total = len(data)
    entropy = -sum((c / total) * math.log2(c / total) for c in counts.values())
    return round(entropy, 4)


def analyze_strings(file_bytes: bytes) -> dict:
    all_strings = extract_strings(file_bytes)
    suspicious = filter_suspicious(all_strings)
    entropy = compute_entropy(file_bytes)

    return {
        "total_strings": len(all_strings),
        "suspicious_strings": suspicious[:50],  # cap at 50
        "entropy": entropy,
        "entropy_note": (
            "High entropy (>7.0) suggests encryption/packing"
            if entropy > 7.0 else
            "Normal entropy range"
        ),
    }
