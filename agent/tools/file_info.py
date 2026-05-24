"""File type detection, hashes, and PE header parsing."""
import hashlib
import struct
import os


MAGIC_SIGNATURES = {
    b"\x4D\x5A": "PE/Windows Executable (MZ)",
    b"\x7FELF": "ELF/Linux Executable",
    b"\xCA\xFE\xBA\xBE": "Java Class / Mach-O FAT Binary",
    b"\xFE\xED\xFA\xCE": "Mach-O 32-bit",
    b"\xFE\xED\xFA\xCF": "Mach-O 64-bit",
    b"PK\x03\x04": "ZIP / JAR / APK",
    b"%PDF": "PDF Document",
    b"\xD0\xCF\x11\xE0": "Microsoft Office (OLE2)",
    b"MZ": "DOS Executable",
}

SUSPICIOUS_SECTIONS = {".upx0", ".upx1", "UPX0", "UPX1", "themida", "aspack"}


def detect_file_type(data: bytes) -> str:
    for magic, name in MAGIC_SIGNATURES.items():
        if data[:len(magic)] == magic:
            return name
    return "Unknown binary"


def compute_hashes(data: bytes) -> dict:
    return {
        "md5": hashlib.md5(data).hexdigest(),
        "sha1": hashlib.sha1(data).hexdigest(),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def parse_pe_imports(data: bytes) -> list[str]:
    """
    Very lightweight PE import DLL name extraction.
    Scans for common suspicious DLL imports without pefile dependency.
    """
    suspicious_dlls = [
        "kernel32.dll", "advapi32.dll", "wininet.dll",
        "ws2_32.dll", "ntdll.dll", "msvcrt.dll",
        "shell32.dll", "urlmon.dll", "winsock",
    ]
    found = []
    data_lower = data.lower()
    for dll in suspicious_dlls:
        if dll.encode() in data_lower:
            found.append(dll)
    return found


def get_file_info(file_bytes: bytes, filename: str = "") -> dict:
    hashes = compute_hashes(file_bytes)
    file_type = detect_file_type(file_bytes)
    imports = parse_pe_imports(file_bytes)

    return {
        "filename": filename,
        "file_size": len(file_bytes),
        "file_type": file_type,
        "hashes": hashes,
        "imports_found": imports,
        "is_pe": file_bytes[:2] == b"MZ",
        "is_elf": file_bytes[:4] == b"\x7FELF",
    }
