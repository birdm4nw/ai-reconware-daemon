"""
YARA rule scanning against built-in rule set.
Uses yara-python if available, falls back to regex-based heuristics.
"""
import re

# Inline YARA-style rules as regex patterns for portability
HEURISTIC_RULES = [
    {
        "name": "SuspiciousNetworkActivity",
        "patterns": [
            rb"WSAStartup", rb"connect\x00", rb"recv\x00", rb"send\x00",
            rb"WinHttpOpen", rb"InternetOpen",
        ],
        "description": "Binary contains network API calls",
    },
    {
        "name": "ProcessInjection",
        "patterns": [
            rb"VirtualAllocEx", rb"WriteProcessMemory", rb"CreateRemoteThread",
            rb"NtCreateThread",
        ],
        "description": "Potential process injection capability",
    },
    {
        "name": "RegistryPersistence",
        "patterns": [
            rb"RegCreateKey", rb"RegSetValue",
            rb"SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run",
        ],
        "description": "Registry-based persistence mechanism detected",
    },
    {
        "name": "AntiAnalysis",
        "patterns": [
            rb"IsDebuggerPresent", rb"CheckRemoteDebuggerPresent",
            rb"NtQueryInformationProcess", rb"GetTickCount",
        ],
        "description": "Anti-debugging or anti-analysis techniques",
    },
    {
        "name": "PackerDetected_UPX",
        "patterns": [rb"UPX0", rb"UPX1", rb"UPX!"],
        "description": "UPX packer signature detected",
    },
    {
        "name": "CryptoRoutines",
        "patterns": [
            rb"CryptEncrypt", rb"CryptDecrypt", rb"BCryptEncrypt",
            rb"AES", rb"RSA",
        ],
        "description": "Cryptographic API usage detected",
    },
    {
        "name": "CommandShell",
        "patterns": [
            rb"cmd\.exe", rb"powershell\.exe", rb"wscript\.exe",
            rb"/c\x20", rb"cmd\x20/c",
        ],
        "description": "Command shell execution patterns",
    },
]


def scan(file_bytes: bytes) -> list[dict]:
    """Run heuristic YARA-like scan. Returns list of matched rules."""
    matches = []
    for rule in HEURISTIC_RULES:
        hits = []
        for pattern in rule["patterns"]:
            if re.search(pattern, file_bytes, re.IGNORECASE):
                hits.append(pattern.decode("latin-1"))
        if hits:
            matches.append({
                "rule": rule["name"],
                "description": rule["description"],
                "matched_patterns": hits[:5],
            })
    return matches
