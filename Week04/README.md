Week 4 – Malicious Software

## What this week was about
This week covered malware: viruses, worms, trojans, spyware, rootkits and so on. It looked at how malware spreads, how it hides, and how defenders can detect it. We didn't touch real malware. Instead, I wrote Python code that **simulates** the key behaviours, so I could test the defences safely.

All five sections are in one script, [`week04_malware_lab.py`](week04_malware_lab.py). It only uses Python's standard library, plus matplotlib for the graph:

When it runs, it creates a test folder of files, a baseline CSV, an alerts log and a worm graph.

### Types of malware (quick summary)
| Type | How it spreads | What it does |
|------|---------------|--------------|
| **Virus** | Attaches to other files; needs a user to run them | Changes or damages files |
| **Worm** | Spreads by itself across networks, with no user action | Uses up bandwidth, drops other malware (e.g. WannaCry, Mirai) |
| **Trojan** | Disguised as legitimate software | Opens a backdoor, steals data |
| **Spyware** | Bundled with other software, or through a trojan | Records keystrokes, browsing, passwords |
| **Rootkit** | Installed after a compromise | Hides itself and other malware, often at kernel level |
| **Ransomware** | Phishing, worms, exploits | Encrypts files and demands payment (e.g. Colonial Pipeline in Week 1) |

WEEK 4 QUIZ ATTEMPTS- <img width="1012" height="652" alt="Screenshot 2026-12-06 at 01 53 41" src="https://github.com/user-attachments/assets/37cc8fe2-d6e8-496f-a759-099425a023e7" />


## Section 1 – File Integrity Checker
The script creates a folder of 5 sample files, hashes each one with SHA-256, and saves the file name, hash and timestamp to `baseline.csv`. That's the "known good" state. I read files in 4 KB chunks so it would also work on large files.

<img width="616" height="184" alt="Screenshot 2026-12-06 at 01 46 48" src="https://github.com/user-attachments/assets/58bd1d90-3769-4f31-96a6-9fbc85737ecc" />
: Section 1 output

Changing just one character ("3pm" → "4pm") gives a completely different hash. This is called the avalanche effect, and it's why hashes make good fingerprints.

Both are easy to fake. Section 2 shows this.

A rootkit could intercept file reads, so the checker sees the original clean file. Malware could also change the baseline file itself. That's why real tools (like Tripwire) keep the baseline on read-only or separate storage.

*What about legitimate updates?** A system update changes lots of hashes, which would cause a flood of false alarms. The fix is to check that the update is signed by the vendor, then create a new baseline straight after updating, as part of an approved change process.


# Section 2 – Detecting Suspicious Changes
I simulated four attacks on the monitored folder:
1. Code added to the end of `app.py`
2. `config.ini` changed, but kept **the same file size**, with the **original timestamp put back** using `os.utime()`
3. `users.csv` deleted
4. An unknown file, `svchost_update.py`, dropped in (malware often uses names that look like Windows system files)

<img width="613" height="245" alt="Screenshot 2026-12-06 at 01 48 00" src="https://github.com/user-attachments/assets/343a3503-9c37-4f64-8f1b-239bbfcb843f" />
 Section 2 output

The checker caught all four, including the sneaky `config.ini` change. The output shows that the size (31 bytes) and timestamp didn't change, so only the hash gave it away.

I also added an **automatic response**, which the lab asked how to do: modified or deleted files are restored from a clean backup, and unknown new files are moved to a `quarantine/` folder. Re-checking afterwards showed everything matched the baseline again.

![Uploading Screenshot 2026-12-06 at 01.48.43.png…]()
How does it work with antivirus?Antivirus looks for *known bad* things. Integrity checking spots *any change*, so it can catch brand-new malware that antivirus has no signature for.

Limitations If a rootkit is running at kernel level, it controls what my script sees when it reads a file. The check would have to be run from outside the infected system, for example by booting from a USB stick.

---

## Section 3 – Signature-Based Detection
The scanner searches files for the lab's signatures: `eval(`, `base64.b64decode`, `socket.connect`, `exec(` and `import os`. The sample files are only text and are never run.

<img width="633" height="148" alt="Screenshot 2026-12-06 at 01 49 25" src="https://github.com/user-attachments/assets/b09d8070-10b7-46bb-9955-21820f4662f8" />
: Section 3 output

| File | What it really is | Result |
|------|------------------|--------|
| `clean_calculator.py` | Harmless | Clean ✅ |
| `suspicious_loader.py` | Decodes a payload, connects out, runs it | Flagged ✅ |
| `obfuscated_loader.py` | **Does exactly the same thing**, but hides it with `'ex' + 'ec'` | **Missed** ❌ false negative |
| `backup_script.py` | Harmless backup script | **Flagged** ❌ false positive |

This shows both main problems with signatures. Splitting a string in two was enough to hide every signature. The suspicious loader also used `s.connect()` rather than `socket.connect()`, so that signature missed too. Signatures only match the exact text they were written for.

**Polymorphic and metamorphic malware** changes its own code every time it spreads (by encrypting itself with a different key, or rewriting its instructions), so no fixed signature ever matches it. **Could attackers cause false alarms on purpose?** Yes. Putting harmless signature-like strings in files could flood analysts with alerts, so that real ones get ignored. **Heuristic and behavioural scanners** look at what a program *does* when it runs, such as connecting out or changing system files, so obfuscation doesn't hide it.

---

Section 4 – Worm Propagation Simulation
I simulated a network of 1,000 hosts, 40% of them vulnerable. Each infected host scans random addresses every step, and any vulnerable host it hits becomes infected.

<img width="625" height="303" alt="Screenshot 2026-12-06 at 01 50 46" src="https://github.com/user-attachments/assets/9222260c-02ac-4ad7-9b08-bfd28ff0d6ba" />



| Scenario | 50% infected | 90% infected |
|----------|-------------|--------------|
| Random, 3 scans/step | step 10 | step 13 |
| Random, **6 scans/step (doubled)** | step 6 | step 8 |
| Local subnet, 3 scans/step | step 11 | step 14 |
| **Rate-limited to 1 scan/step** | step 27 | step 33 |

- The curve is an **S-shape**: slow at first, then explosive, then flat once there's nobody left to infect. By the time you notice a worm, it's already in the steep part.
- **Doubling the scan rate** made it roughly twice as fast to reach 90%.
- **Local subnet scanning** was slightly slower here, because the worm kept re-scanning hosts in a subnet it had already filled. In real networks, though, local scanning works well for worms: hosts on the same subnet often share the same unpatched software, and internal traffic usually isn't filtered by the firewall.
- **Rate limiting** worked best. It slowed the worm down about 2.5×, which gives defenders time to patch and isolate machines. It's also easy to apply, because normal users rarely connect to many new addresses per second.

---

## Section 5 – Countermeasure Prototype: Network Anomaly Monitor
For the design challenge, I built a monitor that reads a log of outbound connections, groups it into 10-second windows, and raises an alert if one host makes **more than 40 connections**, or contacts **more than 25 different addresses**. In my simulated traffic, host `10.0.0.13` gets infected at 30 seconds and starts scanning port 445 (the SMB port that WannaCry used).

<img width="645" height="285" alt="Screenshot 2026-12-06 at 01 51 10" src="https://github.com/user-attachments/assets/f2abaead-620b-41c6-bb6a-1a03cb24a828" />
: Section 5 output

The monitor flagged `10.0.0.13` in every window after it was infected, and wrote the alerts to `alerts.log` with a recommendation to isolate the host. It then reuses my Section 2 integrity checker as a second, host-based layer.

**Tuning the threshold:**

| Threshold | Real detections | False positives |
|-----------|----------------|-----------------|
| 3 | 3/3 | 21 |
| 10 | 3/3 | 5 |
| **40** | **3/3** | **0** |
| 200 | 1/3 | 0 |

Too low, and normal users trigger constant alerts. Analysts then start ignoring them (alert fatigue). Too high, and you miss the attack. Counting **unique destinations** as well helps a lot, because a worm contacts many *different* addresses, while normal users go back to the same few sites.

### My layered defence plan
| Layer | Control | What it stops |
|-------|---------|---------------|
| Prevent | Patching, least privilege, email filtering, user awareness training | Most infections before they start |
| Detect (host) | File integrity monitoring (Sections 1–2), behavioural antivirus/EDR | Changed or dropped files |
| Detect (network) | Outbound connection monitoring (Section 5), IDS | Worm scanning, connections to command-and-control servers |
| Contain | Rate limiting, network segmentation, isolating infected hosts | Spread across the network (Section 4) |
| Recover | Offline backups, incident response plan | Ransomware, destroyed files |

**Which layer usually fails first?** Prevention, and usually it's patching or people. WannaCry spread using a Windows flaw that Microsoft had patched two months earlier. Most other outbreaks start with someone opening a phishing email.

---

## Problems I ran into
- **Faking the timestamp:** To prove hashes beat timestamps, I needed to change a file without its "modified" time changing. I used `os.stat()` to save the original times, then `os.utime()` to put them back after editing.
- **Counting detections properly:** At first my threshold test counted alerts on the infected host from *before* it was infected as real detections. I changed it so only alerts from after 30 seconds count. Otherwise the results looked better than they really were.
- **Random results:** Every run of the worm simulation came out different, which made comparing scenarios hard. I set a fixed random seed so every scenario uses the same network and the comparison is fair.
- **Keeping it safe:** The signature samples are plain text files that are scanned but never run, and the "malware" in Section 2 just writes text. The script never runs any downloaded code.

## Reflection
This lab showed me that no single detection method works on its own. Signature scanning missed malware that I'd hidden with one string split, and flagged a harmless backup script. Integrity checking caught every file change, including one where I'd faked the size and timestamp, but it can't tell a malicious change from a legitimate update, and a rootkit could blind it completely. Network monitoring spotted the worm by its behaviour, but only after it started spreading. Each method covers the others' blind spots, which is what defence in depth means in practice.

The worm simulation made the speed of spread feel real. The S-curve means a worm looks harmless for the first few steps, then infects most vulnerable machines in a handful more, which matches how WannaCry hit the NHS within hours. The most useful finding was how well **rate limiting** works. It didn't stop the worm, but it slowed it down by about 2.5×, and in a real incident that extra time is when you patch and isolate machines.

The threshold tuning was the most "real-world" part for me. Picking a number is a trade-off: too low and the SOC drowns in false alarms, too high and attacks get through. This is exactly the kind of tuning SOC analysts do with SIEM rules, which is the job I'm aiming for.

**Next steps:** Run the network monitor against real connection data using `psutil` or a Wireshark capture, and try YARA rules, which are the industry-standard way of writing malware signatures.
