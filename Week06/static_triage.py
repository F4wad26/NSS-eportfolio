# static_triage.py
# Week 6 - Static analysis of a Windows executable (Procmon.exe from Sysinternals).
# The file is only READ, never run - which is the whole idea of static analysis,
# and it can't run on a Mac anyway.
#
#   pip3 install pefile yara-python
#   python3 static_triage.py Procmon.exe
#
# Runs all lab tasks in order: hashes -> avalanche test -> strings -> PE header
# -> imports -> IOCs -> YARA -> saves a triage report (triage_report.json).

import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone

import pefile

try:
    import yara
except ImportError:
    yara = None

SAMPLE = sys.argv[1] if len(sys.argv) > 1 else "Procmon.exe"


def heading(title):
    print("\n" + "=" * 66)
    print(title)
    print("=" * 66)


# ---------------------------------------------------------------------------
# 1. Hashes
# ---------------------------------------------------------------------------
def compute_hashes(path):
    hashes = {a: hashlib.new(a) for a in ("md5", "sha1", "sha256")}
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):  # read in chunks, not all at once
            for h in hashes.values():
                h.update(chunk)
    return {a: h.hexdigest() for a, h in hashes.items()}


def task_hashes():
    heading("1. HASHES (Indicators of Compromise)")
    hashes = compute_hashes(SAMPLE)
    with open(SAMPLE, "rb") as f:
        size = len(f.read())
    print(f"File:   {SAMPLE}  ({size:,} bytes)")
    for algo, value in hashes.items():
        print(f"{algo.upper():<7} {value}   ({len(value) * 4} bits)")

    # Avalanche effect - change ONE byte in a copy (never the original)
    copy = "modified_copy.bin"
    shutil.copy(SAMPLE, copy)
    with open(copy, "r+b") as f:
        f.seek(-1, 2)
        last = f.read(1)
        f.seek(-1, 2)
        f.write(bytes([last[0] ^ 0x01]))
    changed = compute_hashes(copy)
    diff = sum(a != b for a, b in zip(hashes["sha256"], changed["sha256"]))
    print(f"\nAvalanche test - flipped 1 bit in the last byte of a copy:")
    print(f"  original SHA256: {hashes['sha256']}")
    print(f"  modified SHA256: {changed['sha256']}")
    print(f"  {diff} of 64 hex characters changed")
    return hashes, size


# ---------------------------------------------------------------------------
# 2. Strings
# ---------------------------------------------------------------------------
def extract_strings(data, min_len=4):
    ascii_strings = [s.decode() for s in re.findall(rb"[ -~]{%d,}" % min_len, data)]
    # Windows programs store a lot of text as UTF-16 (each letter followed by \x00).
    # The lab's regex misses these, so I search for them too.
    wide = [s.decode("utf-16le") for s in re.findall(rb"(?:[ -~]\x00){%d,}" % min_len, data)]
    return ascii_strings, wide


def task_strings(data):
    heading("2. STRING EXTRACTION")
    ascii_s, wide_s = extract_strings(data)
    print(f"ASCII strings found:  {len(ascii_s):,}")
    print(f"UTF-16 strings found: {len(wide_s):,}  (the lab's ASCII-only regex misses these)")

    all_strings = ascii_s + wide_s
    categories = {
        "DLLs": [s for s in all_strings if re.search(r"\w+\.dll\b", s, re.I)],
        "Registry keys": [s for s in all_strings if re.search(r"HKEY_|\\Software\\|\\CurrentControlSet\\", s, re.I)],
        "File paths": [s for s in all_strings if re.search(r"[A-Za-z]:\\|%\w+%\\", s)],
        "URLs": [s for s in all_strings if re.search(r"https?://", s, re.I)],
    }
    for name, items in categories.items():
        unique = sorted(set(items))
        print(f"\n{name} ({len(unique)} unique), first 6:")
        for s in unique[:6]:
            print("   ", s[:90])
    return all_strings


# ---------------------------------------------------------------------------
# 3. PE header
# ---------------------------------------------------------------------------
MACHINES = {0x14c: "x86 (32-bit)", 0x8664: "x64 (64-bit)", 0xaa64: "ARM64"}


def task_pe(pe):
    heading("3. PE HEADER INSPECTION")
    fh, oh = pe.FILE_HEADER, pe.OPTIONAL_HEADER
    compiled = datetime.fromtimestamp(fh.TimeDateStamp, timezone.utc)
    signed = pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size > 0  # Authenticode certificate table
    print(f"Machine:        {MACHINES.get(fh.Machine, hex(fh.Machine))}")
    print(f"Compiled:       {compiled:%Y-%m-%d %H:%M} UTC  (can be faked by malware)")
    print(f"Entry point:    {hex(oh.AddressOfEntryPoint)}")
    print(f"Image base:     {hex(oh.ImageBase)}")
    print(f"Sections:       {fh.NumberOfSections}")
    print(f"Digitally signed: {'yes' if signed else 'no'}")

    print("\nSections (entropy close to 8 = compressed/encrypted, a sign of packing):")
    print(f"  {'Name':<10}{'Virtual size':>14}{'Raw size':>12}{'Entropy':>10}")
    packed = False
    for s in pe.sections:
        name = s.Name.rstrip(b"\x00").decode(errors="ignore")
        ent = s.get_entropy()
        flag = "  <- high" if ent > 7.2 else ""
        packed |= ent > 7.2
        print(f"  {name:<10}{s.Misc_VirtualSize:>14,}{s.SizeOfRawData:>12,}{ent:>10.2f}{flag}")
    return {"machine": MACHINES.get(fh.Machine, hex(fh.Machine)), "compiled": str(compiled),
            "entry_point": hex(oh.AddressOfEntryPoint), "image_base": hex(oh.ImageBase),
            "signed": signed, "high_entropy_section": packed}


# ---------------------------------------------------------------------------
# 4. Imports
# ---------------------------------------------------------------------------
SUSPICIOUS_APIS = {
    "CreateRemoteThread": "process injection",
    "VirtualAllocEx": "allocating memory in another process",
    "WriteProcessMemory": "writing into another process",
    "GetProcAddress": "dynamic API resolving (hides imports)",
    "LoadLibraryA": "loading DLLs at runtime",
    "LoadLibraryW": "loading DLLs at runtime",
    "WinExec": "running other programs",
    "ShellExecuteA": "running other programs",
    "ShellExecuteW": "running other programs",
    "URLDownloadToFileA": "downloading files",
    "InternetOpenA": "internet access",
    "RegSetValueExW": "writing to the registry (persistence)",
    "SetWindowsHookExW": "hooking input (keyloggers)",
    "OpenProcessToken": "changing privileges",
    "AdjustTokenPrivileges": "gaining privileges",
    "IsDebuggerPresent": "anti-debugging",
}


def task_imports(pe):
    heading("4. IMPORTED DLLs AND FUNCTIONS")
    imports = {}
    for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
        dll = entry.dll.decode()
        imports[dll] = [imp.name.decode() if imp.name else f"ordinal_{imp.ordinal}"
                        for imp in entry.imports]
    total = sum(len(v) for v in imports.values())
    print(f"{len(imports)} DLLs, {total} functions imported\n")
    for dll, funcs in imports.items():
        print(f"  {dll:<28} {len(funcs):>4} functions   e.g. {', '.join(funcs[:3])}")

    flagged = [(f, why, dll) for dll, funcs in imports.items()
               for f in funcs if f in SUSPICIOUS_APIS for why in [SUSPICIOUS_APIS[f]]]
    print(f"\n'Suspicious' APIs present ({len(flagged)}):")
    for f, why, dll in flagged:
        print(f"  {f:<24} {why:<38} ({dll})")
    if not flagged:
        print("  none")
    return imports, flagged


# ---------------------------------------------------------------------------
# 5. IOCs
# ---------------------------------------------------------------------------
def task_iocs(all_strings):
    heading("5. INDICATORS OF COMPROMISE (IOCs)")
    text = "\n".join(all_strings)
    urls = sorted(set(re.findall(r"https?://[^\s\"'<>]+", text)))
    ip_candidates = set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text))
    # The lab's IP regex also matches version numbers like 10.0.19041.1 - only keep
    # ones where every part is 0-255, and note that many are still version strings
    ips = sorted(ip for ip in ip_candidates if all(int(p) <= 255 for p in ip.split(".")))
    domains = sorted(set(re.findall(r"\b(?:[a-z0-9-]+\.)+(?:com|net|org|io|ru|cn)\b", text, re.I)))
    print(f"URLs ({len(urls)}):")
    for u in urls[:10]:
        print("   ", u)
    print(f"\nDomains ({len(domains)}): {', '.join(domains[:12])}")
    print(f"\nIP-like values ({len(ips)}): {', '.join(ips[:12])}")
    print("   (check these by hand - most are version numbers, not real addresses)")
    return {"urls": urls, "domains": domains, "ip_like": ips}


# ---------------------------------------------------------------------------
# 6. YARA
# ---------------------------------------------------------------------------
YARA_RULES = r"""
rule ContainsHTTP {
    meta: description = "Lab rule - any http string"
    strings: $s = "http"
    condition: $s
}
rule Sysinternals_Tool {
    meta: description = "Identifies a Sysinternals binary"
    strings:
        $a = "Sysinternals" wide ascii nocase
        $b = "Mark Russinovich" wide ascii
    condition: uint16(0) == 0x5A4D and any of them
}
rule Process_Injection_APIs {
    meta: description = "Imports used together for code injection"
    strings:
        $a = "VirtualAllocEx"
        $b = "WriteProcessMemory"
        $c = "CreateRemoteThread"
    condition: uint16(0) == 0x5A4D and all of them
}
rule Possible_Downloader {
    meta: description = "Download + execute pattern"
    strings:
        $d = "URLDownloadToFile" nocase
        $e1 = "WinExec"
        $e2 = "ShellExecute"
    condition: $d and any of ($e*)
}
"""


def task_yara():
    heading("6. YARA RULES")
    if yara is None:
        print("yara-python isn't installed - run: pip3 install yara-python")
        return []
    rules = yara.compile(source=YARA_RULES)
    matches = rules.match(SAMPLE)
    names = [m.rule for m in matches]
    for rule in ("ContainsHTTP", "Sysinternals_Tool", "Process_Injection_APIs", "Possible_Downloader"):
        print(f"  {rule:<26} {'MATCH' if rule in names else 'no match'}")
    return names


# ---------------------------------------------------------------------------
# Run everything and save a report
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    with open(SAMPLE, "rb") as f:
        data = f.read()
    hashes, size = task_hashes()
    all_strings = task_strings(data)
    pe = pefile.PE(SAMPLE)
    header = task_pe(pe)
    imports, flagged = task_imports(pe)
    iocs = task_iocs(all_strings)
    yara_matches = task_yara()

    heading("TRIAGE VERDICT")
    print(f"Digitally signed:        {header['signed']}")
    print(f"High-entropy section:    {header['high_entropy_section']}")
    print(f"'Suspicious' APIs:       {len(flagged)}")
    print(f"YARA matches:            {', '.join(yara_matches) or 'none'}")

    report = {"file": SAMPLE, "size": size, "hashes": hashes, "pe_header": header,
              "imports": imports, "suspicious_apis": [f for f, _, _ in flagged],
              "iocs": iocs, "yara_matches": yara_matches,
              "analysed": datetime.now().isoformat(timespec="seconds")}
    with open("triage_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print("\nFull report saved to triage_report.json")
