# Week 7 – Penetration Testing

# What this week was about
A penetration test is an **authorised**, simulated attack used to find weaknesses before real attackers do. This week covered the main phases of a pen test, the different types of test, and the first practical steps: reconnaissance and scanning, done in Python.

I put the whole lab into one script, [`week07_pentest_lab.py`](week07_pentest_lab.py). It follows the pen-test methodology from recon to the final report:
```
python3 week07_pentest_lab.py
```

| File | What it is |
|------|------------|
| [`week07_pentest_lab.py`](week07_pentest_lab.py) | Recon, black-box header check, port scanner with banner grabbing, Nmap, report writer |
| [`pentest_report.md`](pentest_report.md) | The findings report the script writes, sorted by severity |

> **Ethics and scope:** The only machine I actively scanned was **my own laptop (127.0.0.1)**. For the public domain, I only used passive or low-risk lookups (DNS, public IP registration, WHOIS and one normal web request), which is the same information a browser gets. Scanning someone else's systems without written permission is illegal under the **Computer Misuse Act 1990**. A real pen test always starts with a signed scope agreement, called the **rules of engagement**.

---

# Pen testing methodology
| Phase | What happens | Where it is in my script |
|-------|-------------|------------------------|
| 1. Reconnaissance | Collect information (passive = no contact with the target, active = some contact) | Section 1 (domain lookup) and Section 2 (headers) |
| 2. Scanning / Enumeration | Find hosts, open ports and services | Section 3 (my port scanner) and Section 4 (Nmap) |
| 3. Vulnerability assessment | Match services and versions to known weaknesses (CVEs) | Banner grabbing finds an old OpenSSH version |
| 4. Exploitation | Try to break in | Not done: out of scope for this lab |
| 5. Post-exploitation | Keep or expand access | Not done |
| 6. Reporting | Write up findings with their severity | Section 5 (`pentest_report.md`) |

# Types of test
| | Black box | White box |
|---|-----------|-----------|
| Tester knows | Almost nothing, like an outside attacker | Everything: code, network diagrams, credentials |
| Strength | Realistic: shows what an outsider can see | Thorough and efficient: nothing is hidden |
| Weakness | Time is spent on discovery, and things can be missed | Less realistic |

There's also **grey box**, which sits in between, such as testing with a normal user's login. That's the most common in practice. The lab's test types are **bespoke software** testing (for example a custom web app, like my Week 5 app), **scenario-driven** testing (a lost laptop, an insider threat) and **detection and response** testing, which checks whether the SOC actually notices the attack. That last one ties directly to Weeks 4 and 6.

---

# 1. Reconnaissance – Domain Lookup
The lab script finds a domain's IP address, then asks a free API (ipapi.co) who owns that IP. I improved it in three ways:
- `gethostbyname_ex()` returns **all** IP addresses. More than one usually means a load balancer or a CDN (content delivery network) is in front of the real server, which tells an attacker the real server is hidden.
- It shows the **ASN** (the network owner), which helps work out whether a site is self-hosted or in the cloud.
- It runs a **real WHOIS lookup** using the `whois` command built into macOS, to get the registrar, creation and expiry dates, and name servers. The lab's ipapi call actually describes the IP address, not the domain registration, so it isn't really a WHOIS lookup.

I used `python.org` because the lab's example, `python.com`, isn't the official Python site, and I wanted a target that clearly belongs to the organisation I meant to look up.


<img width="557" height="227" alt="Screenshot 2026-12-06 at 14 40 51" src="https://github.com/user-attachments/assets/1b3859b6-f4a8-4b19-b65c-af2af142a3b6" />

## 2. Black Box Recon – Web Server Headers
A single `HEAD` request shows what the server reveals about itself. I extended the lab code to:
- **Follow redirects** (for example from HTTP to HTTPS), so the headers come from the real final page
- Show headers that leak information, like `Server`, `X-Powered-By` and `Via`. A version number here lets an attacker look up CVEs straight away.
- **Check the security headers** from Week 5 (HSTS, CSP, X-Frame-Options and others) and log each missing one as a finding

If `Server` says "Unknown", the admin has hidden it on purpose, which is good practice. An attacker would then fall back on tools like Nmap, which identify the software from how it behaves.

<img width="1436" height="219" alt="Screenshot 2026-12-06 at 14 41 09" src="https://github.com/user-attachments/assets/97c81873-d1f6-4950-b93f-8a291424e2e0" />


## 3. Port Scanning (my own laptop)
A port scanner tries to connect to each port. If `connect_ex()` returns 0, something is listening. So the scan had something to find, my script starts two **test services** on my laptop: a web server on port 8080 and a fake SSH service on port 2222 that announces itself as an **old OpenSSH 7.4**.

| | Lab scanner | My scanner |
|---|-------------|------------|
| Ports | 4 | 1,031 (1–1024 + common high ports) |
| Method | One at a time, 1s timeout | 100 threads at once, 0.5s timeout |
| Output | Port numbers only | Port, service name and **banner** |

My scanner checked over 250 times more ports in about the same time, because it waits on lots of connections at once instead of one by one.

**Banner grabbing** is what turns scanning into vulnerability assessment. The fake SSH service replied with `SSH-2.0-OpenSSH_7.4`, and OpenSSH versions up to 7.7 have a known flaw (**CVE-2018-15473**) that lets attackers check which usernames exist. So the script logs it as a **High** finding. The web server on 8080 revealed `SimpleHTTP/0.6 Python/3.x`. Python's simple server lists the files in its folder, which would be a data leak if it were left running on a real network.

The scan might also find services that macOS runs itself. Port 5000, for example, is used by the AirPlay Receiver. In a real test, every open port has to be explained. An unexpected open port is often the most important finding.

## 4. Nmap
Nmap is the industry-standard scanner. With `-sV` it works out the service and version from how each port responds, not just from banners, and it can also detect the operating system and run vulnerability scripts (NSE). My script uses the lab's `python-nmap` code, but it first checks that Nmap is installed and skips that section with instructions if it isn't (`brew install nmap`), instead of crashing.

## 5. Reporting
Every finding the script makes is stored with a phase and a severity, then written to `pentest_report.md`, sorted with the most serious first. Reporting is the part the client actually pays for: a scan nobody can understand is useless. A real report would also include an executive summary, evidence for each finding, and how to fix it.

<img width="1435" height="122" alt="Screenshot 2026-12-06 at 14 43 41" src="https://github.com/user-attachments/assets/6fadfccc-81ce-4763-ad70-8974df70050e" />


## Problems I ran into
- **Nothing to find:** Scanning my laptop with the lab's 4 ports found nothing open, which doesn't show much. Starting my own test services gave the scan something realistic to find, without touching anyone else's machine.
- **Slow scanning:** At one port per second, scanning 1,024 ports would take over 15 minutes. Using a thread pool brought it down to around a second.
- **ipapi.co rate limiting:** The free API sometimes returns an error instead of data when it's used too often. I made the script show the error message instead of crashing.
- **"WHOIS" that wasn't WHOIS:** The lab's API gives details about the IP address, not the domain registration. I added the real `whois` command to get the actual registration details.
- **Port already in use:** Running the script twice quickly can fail if port 8080 or 2222 is still held by the previous run. Waiting a few seconds fixes it.

## Reflection
The biggest takeaway for me is how much an attacker can learn **before** sending a single attack. From public DNS, WHOIS and one ordinary web request, I could see who hosts a site, whether it uses a CDN, what server software it runs, and which security headers are missing, all without doing anything illegal. That's why organisations should hide version numbers and be careful about what their systems give away.

Banner grabbing made the link between scanning and vulnerabilities concrete. An open port isn't a problem in itself. The problem is **what's behind it and how old it is**. Seeing `OpenSSH_7.4` and connecting it to a specific CVE is the same thinking as Week 6's static analysis: collect indicators, then interpret them. It also shows why patching matters, which keeps coming up all the way back to Equifax in Week 1.

The ethics part stood out more this week than any other, because the techniques are exactly what criminals use. The only difference is **permission and scope**. That's why I actively scanned only my own laptop. Having worked in physical security, the comparison is simple: checking the doors of your own building is a security patrol, and checking the doors of someone else's building is attempted burglary.

**Next steps:** Install Nmap and compare its `-sV` results with my banner grabber, try OS detection (`-O`), and practise the full methodology legally on HackTheBox or TryHackMe machines, which are built to be attacked.
