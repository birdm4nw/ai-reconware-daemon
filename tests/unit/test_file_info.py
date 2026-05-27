"""Unit tests for agent/tools/file_info.py — file type detection, hashing, PE parsing."""
import hashlib
import pytest
from agent.tools.file_info import (
    detect_file_type,
    compute_hashes,
    parse_pe_imports,
    get_file_info,
)

pytestmark = pytest.mark.unit


class TestDetectFileType:
    """detect_file_type: identifies files by magic bytes."""

    def test_pe_mz_header(self):
        data = b"MZ" + b"\x00" * 100
        assert "PE" in detect_file_type(data) or "DOS" in detect_file_type(data)

    def test_elf_header(self):
        data = b"\x7FELF" + b"\x00" * 100
        assert "ELF" in detect_file_type(data)

    def test_pdf_header(self):
        data = b"%PDF-1.4" + b"\x00" * 100
        assert "PDF" in detect_file_type(data)

    def test_zip_header(self):
        data = b"PK\x03\x04" + b"\x00" * 100
        assert "ZIP" in detect_file_type(data)

    def test_unknown(self):
        data = b"\x01\x02\x03\x04" * 10
        assert "Unknown" in detect_file_type(data)

    def test_empty_data(self):
        result = detect_file_type(b"")
        assert "Unknown" in result


class TestComputeHashes:
    """compute_hashes: MD5, SHA-1, SHA-256 of raw bytes."""

    def test_known_hash(self):
        data = b"reconware test data"
        result = compute_hashes(data)
        assert result["md5"] == hashlib.md5(data).hexdigest()
        assert result["sha1"] == hashlib.sha1(data).hexdigest()
        assert result["sha256"] == hashlib.sha256(data).hexdigest()

    def test_empty_data(self):
        result = compute_hashes(b"")
        assert result["md5"] == hashlib.md5(b"").hexdigest()

    def test_returns_three_keys(self):
        result = compute_hashes(b"abc")
        assert set(result.keys()) == {"md5", "sha1", "sha256"}

    def test_hex_format(self):
        result = compute_hashes(b"test")
        for key in result:
            assert all(c in "0123456789abcdef" for c in result[key])


class TestParsePeImports:
    """parse_pe_imports: scans for suspicious DLL names in binary data."""

    def test_finds_kernel32(self):
        data = b"\x00\x00kernel32.dll\x00\x00ws2_32.dll\x00\x00"
        imports = parse_pe_imports(data)
        assert "kernel32.dll" in imports
        assert "ws2_32.dll" in imports

    def test_no_imports_in_clean_data(self):
        data = b"Hello this is clean text with no DLLs"
        imports = parse_pe_imports(data)
        assert len(imports) == 0

    def test_case_insensitive(self):
        data = b"\x00KERNEL32.DLL\x00ADVAPI32.DLL\x00"
        imports = parse_pe_imports(data)
        assert len(imports) >= 2

    def test_multiple_suspicious_dlls(self):
        dlls = b"kernel32.dll\x00advapi32.dll\x00wininet.dll\x00ws2_32.dll\x00ntdll.dll"
        imports = parse_pe_imports(dlls)
        assert len(imports) == 5


class TestGetFileInfo:
    """get_file_info: combined file analysis."""

    def test_pe_file_info(self):
        data = b"MZ" + b"\x00" * 50 + b"kernel32.dll\x00ws2_32.dll"
        result = get_file_info(data, filename="malware.exe")
        assert result["filename"] == "malware.exe"
        assert result["file_size"] == len(data)
        assert result["is_pe"] is True
        assert result["is_elf"] is False
        assert "hashes" in result
        assert "kernel32.dll" in result["imports_found"]

    def test_elf_file_info(self):
        data = b"\x7FELF" + b"\x00" * 100
        result = get_file_info(data, filename="binary.elf")
        assert result["is_elf"] is True
        assert result["is_pe"] is False

    def test_returns_all_expected_keys(self):
        data = b"\x00" * 10
        result = get_file_info(data)
        expected_keys = {"filename", "file_size", "file_type", "hashes",
                         "imports_found", "is_pe", "is_elf"}
        assert expected_keys == set(result.keys())
