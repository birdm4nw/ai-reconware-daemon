"""Unit tests for agent/tools/binary_strings.py — string extraction & entropy."""
import pytest
import os
from agent.tools.binary_strings import (
    extract_strings,
    filter_suspicious,
    compute_entropy,
    analyze_strings,
)

pytestmark = pytest.mark.unit


class TestExtractStrings:
    """extract_strings: pulls ASCII printable sequences >= min_length."""

    def test_basic_extraction(self):
        data = b"hello world\x00\x01\x02short\x00longstring here"
        strings = extract_strings(data, min_length=4)
        assert "hello world" in strings
        assert "longstring here" in strings

    def test_respects_min_length(self):
        data = b"ab\x00abcd\x00abcdefgh"
        strings = extract_strings(data, min_length=4)
        assert "ab" not in strings
        assert "abcd" in strings
        assert "abcdefgh" in strings

    def test_empty_input(self):
        assert extract_strings(b"") == []

    def test_no_printable(self):
        data = bytes(range(0, 0x20))  # all control chars
        assert extract_strings(data, min_length=4) == []

    def test_binary_with_urls(self):
        data = b"\x00\x00https://evil.com/payload\x00\x00"
        strings = extract_strings(data, min_length=4)
        assert any("https://evil.com" in s for s in strings)


class TestFilterSuspicious:
    """filter_suspicious: keeps only strings matching known malware patterns."""

    def test_flags_cmd_exe(self):
        result = filter_suspicious(["cmd.exe", "innocuous_string", "hello"])
        assert "cmd.exe" in result
        assert "hello" not in result

    def test_flags_ip_address(self):
        result = filter_suspicious(["192.168.1.1", "normal_text"])
        assert "192.168.1.1" in result

    def test_flags_urls(self):
        result = filter_suspicious(["https://malware.com/dl", "readme.txt"])
        assert len(result) == 1

    def test_flags_registry_keys(self):
        result = filter_suspicious(["HKEY_LOCAL_MACHINE\\Software\\Run", "data"])
        assert len(result) == 1

    def test_flags_suspicious_apis(self):
        apis = ["CreateProcess", "VirtualAlloc", "WriteProcessMemory", "ShellExecute"]
        result = filter_suspicious(apis)
        assert len(result) == 4

    def test_empty_input(self):
        assert filter_suspicious([]) == []

    def test_no_suspicious(self):
        assert filter_suspicious(["hello", "world", "test"]) == []


class TestComputeEntropy:
    """compute_entropy: Shannon entropy of byte distribution."""

    def test_zero_entropy(self):
        # All same byte => entropy = 0
        assert compute_entropy(b"\x00" * 1000) == 0.0

    def test_max_entropy(self):
        # All 256 byte values equally distributed => max ~8.0
        data = bytes(range(256)) * 100
        entropy = compute_entropy(data)
        assert 7.9 <= entropy <= 8.0

    def test_low_entropy_text(self):
        data = b"AAAAAABBBBBBCCCCCC"
        entropy = compute_entropy(data)
        assert 1.0 < entropy < 3.0

    def test_empty(self):
        assert compute_entropy(b"") == 0.0

    def test_single_byte(self):
        assert compute_entropy(b"\xff") == 0.0


class TestAnalyzeStrings:
    """analyze_strings: combined analysis returning structured dict."""

    def test_returns_expected_keys(self):
        data = b"MZ\x00" * 50 + b"cmd.exe\x00powershell\x00normal"
        result = analyze_strings(data)
        assert "total_strings" in result
        assert "suspicious_strings" in result
        assert "entropy" in result
        assert "entropy_note" in result

    def test_suspicious_strings_capped(self):
        # Build data with > 50 suspicious strings
        data = b"\x00".join([f"https://evil{i}.com".encode() for i in range(100)])
        result = analyze_strings(data)
        assert len(result["suspicious_strings"]) <= 50

    def test_high_entropy_note(self):
        data = bytes(range(256)) * 100  # max entropy
        result = analyze_strings(data)
        assert "encryption/packing" in result["entropy_note"]

    def test_normal_entropy_note(self):
        data = b"A" * 1000
        result = analyze_strings(data)
        assert "Normal" in result["entropy_note"]
