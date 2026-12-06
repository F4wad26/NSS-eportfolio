# Week 6 – Binary Analysis: Static Malware Triage

## What this week was about
This week covered **static analysis**: examining a program *without running it*, the same way a malware analyst does the first triage of a suspicious file. I analysed **Procmon.exe** (Process Monitor, from Microsoft Sysinternals). It's a safe, legitimate Windows tool, but it has the same file structure as real Windows malware, so all the same techniques apply.

I put every lab task into one script, [`static_triage.py`](static_triage.py), so it runs the whole workflow in order and saves the results as a report:
```
pip3 install pefile yara-python
python3 static_triage.py Procmon.exe
```

| File | What it is |
|------|------------|
| [`static_triage.py`](static_triage.py) | The full triage workflow: hashes, strings, PE header, imports, IOCs, YARA |
| [`triage_report.json`](triage_report.json) | The report the script produces, the kind of thing a SOC pipeline would store |

> The script works on a Mac, where a Windows executable **can't run even by accident**. Static analysis only reads the bytes. That's why it's the safe first step before any dynamic analysis in a sandbox.

### Where static analysis fits
| Stage | What happens | Risk |
|-------|-------------|------|
| **1. Static triage** (this week) | Hashes, strings, headers, imports, YARA | None: the file never runs |
| 2. Dynamic analysis | Run it in an isolated sandbox and watch what it does | Medium: needs isolation |
| 3. Reverse engineering | Disassemble the code (Ghidra, IDA) | Time-consuming, needs expertise |

---

## 1. Hashes
The script calculates the MD5, SHA1 and SHA256 of the file. A hash is a fingerprint. SOC teams share malware hashes as **Indicators of Compromise (IOCs)**, and you can paste a hash into VirusTotal to check a file's reputation without uploading it.

- **MD5** (128-bit) and **SHA1** (160-bit) are broken, because researchers can create two different files with the same hash (collisions). An attacker could make a malicious file match a trusted hash.
- **SHA256** is the industry standard and has no known collisions.

**Avalanche test:** Instead of editing the real file, the script copies it and flips **one bit** in the last byte, then compares the hashes. Because of the avalanche effect, almost every character of the SHA256 changes, typically around 60 of the 64. That's good for spotting tampering, but it's also a weakness for detection: malware authors change one byte per victim, so every copy has a new hash. Hash-based blocklists can only catch exact copies.

## 2. Strings
The lab's regex `[ -~]{4,}` finds runs of 4+ printable characters. I noticed it only finds **ASCII**. Windows programs store a lot of their text as **UTF-16**, where each letter is followed by a zero byte, so the lab version misses a lot of it. My script searches for both and puts the results into groups: DLL names, registry keys, file paths and URLs.

For Procmon, the strings look like what you'd expect from a monitoring tool: Windows DLL names, menu text, registry paths (Procmon monitors the registry), and Sysinternals or Microsoft URLs. In real malware, this step often shows command-and-control domains, odd temp file names, ransom notes or embedded scripts. If a file has almost **no readable strings**, that's suspicious in itself, because it suggests the file is packed or encrypted.

## 3. PE Header
Windows executables use the **Portable Executable (PE)** format. Using `pefile`, the script reads:
- **Entry point:** where the code starts running
- **Image base:** where Windows prefers to load it in memory
- **Machine type, compile timestamp** (easy for malware to fake) and the number of sections
- **Digital signature:** whether there's an Authenticode certificate. Procmon is signed by Microsoft, which is a strong sign the file is legitimate. Most malware is unsigned, or signed with stolen certificates.

I added a **section entropy** check. Entropy measures randomness on a scale of 0–8. Normal code is around 5–6.5. Compressed or encrypted data is close to 8. A high-entropy code section suggests the file is **packed**: the real code is hidden and only unpacked in memory when the program runs, which defeats static analysis. On a legitimate file, a high-entropy section usually holds compressed resources like icons or embedded files.

## 4. Imports
Imports show which Windows functions a program uses, which is a good hint about what it *can* do. Procmon imports from `kernel32.dll`, `user32.dll`, `advapi32.dll` and others.

My script flags APIs that are commonly abused:

| API | Why malware uses it |
|-----|--------------------|
| `VirtualAllocEx` + `WriteProcessMemory` + `CreateRemoteThread` | Injecting code into another process |
| `GetProcAddress` / `LoadLibrary` | Loading functions at runtime, so they don't appear in the import table |
| `RegSetValueEx` | Adding itself to startup (persistence) |
| `URLDownloadToFile` + `WinExec` | Downloading and running a second-stage payload |
| `IsDebuggerPresent` | Behaving differently when an analyst is watching |

**Important lesson:** A legitimate tool like Procmon can still trigger some of these flags, because legitimate programs use `GetProcAddress`, `LoadLibrary` and registry functions all the time. One "suspicious" import proves nothing on its own. What matters is the **combination** (for example, all three injection APIs together) and the **context** (is the file signed, does it have a plausible purpose?).

## 5. IOCs
The script pulls out URLs, domains and IP-like values. I found a problem with the lab's IP regex: it matches **version numbers** like `6.1.0.0` as if they were IP addresses. I added a check that each part is 0–255, but even then most "IPs" found in a normal program are version numbers. **Automatically extracted IOCs always need checking by a person** before they go into a blocklist. Otherwise you can end up blocking legitimate traffic.

## 6. YARA
YARA is the industry tool for writing detection rules. I wrote four rules:

| Rule | What it looks for | Purpose |
|------|------------------|---------|
| `ContainsHTTP` | Any `http` string (the lab's rule) | Shows how a **too-broad** rule matches almost everything |
| `Sysinternals_Tool` | A PE file (`MZ` header) containing "Sysinternals" in ASCII **or UTF-16** | Identifies the tool family |
| `Process_Injection_APIs` | All three injection APIs together | A behaviour-based rule |
| `Possible_Downloader` | Download + execute functions together | A behaviour-based rule |

The lab's `ContainsHTTP` rule would match Procmon, but it would also match nearly every program on a computer, so it's useless for real detection and would bury a SOC in false positives. Good rules combine several conditions, such as a file-type check (`uint16(0) == 0x5A4D`), specific strings and `all of them` logic, so they're precise.

---

## Problems I ran into
- **The lab code is written for Windows** (`C:\Users\...\Procmon.exe`). I'm on a Mac, so I changed the script to take the file path as an argument. `pefile` and `yara-python` work on any OS, because they just read the file's bytes.
- **Editing the .exe in a text editor**, which the lab suggests for the avalanche test, can corrupt the file or change more than one byte. I made the script copy the file and flip exactly one bit in the copy, so the original stays intact.
- **Missing UTF-16 strings:** The lab's ASCII-only regex skips text stored as UTF-16, which Windows programs use heavily. Searching for UTF-16 as well fixes this.
- **False IOCs:** The IP regex matches version numbers as well as addresses, so I added validation and a note to check them by hand.
- **Reading the whole file into memory** works for Procmon, but would be a problem with large files. My hash function reads in 64 KB chunks instead.

## Reflection
This lab made me think like an analyst, because the target is a legitimate file, yet a lot of the usual "warning signs" apply to it: imports like `GetProcAddress`, registry access, URLs, and the lab's broad YARA rule. Judging each finding on its own would flag a Microsoft tool as suspicious. The skill is in weighing the evidence together. For Procmon, a valid Microsoft signature, the plausible imports for a monitoring tool, and strings that match its purpose all point towards benign.

It also showed me the **limits of static analysis**. Changing one byte changes the hash, packing hides the strings and imports, and malware can fake its compile date. Static triage is fast and safe, which makes it perfect for quickly sorting thousands of files in a SOC, but anything uncertain needs to move on to dynamic analysis in a sandbox. This links back to Week 4: hashes and signatures catch *known* threats, and behaviour is needed for the unknown ones.

Writing YARA rules felt the most like real SOC work. The difference between the lab's `ContainsHTTP` rule and my combined rules is the same sensitivity vs false-positive trade-off I found when tuning thresholds in Week 4. That's a skill that keeps coming up in every SOC job description I looked at in Week 1.

**Next steps:** Analyse the same file in a sandbox like ANY.RUN to compare static and dynamic results. Look up its SHA256 on VirusTotal. Try a packed sample with the UPX packer to see how entropy, strings and imports change.
