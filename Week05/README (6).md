# Week 5 – Web Security

## What this week was about
This week was about web application vulnerability scanning: finding security holes in websites before attackers do. Scanners like **Wapiti** do "black-box" testing. They don't look at the source code. Instead, they crawl the site to find every page and form, then send attack payloads into each input and check how the site responds.

Instead of scanning a shared online target, I built **my own deliberately vulnerable web app** in Flask. That way I had full permission to attack it, and I knew exactly which vulnerabilities were in it, so I could check whether the attacks really worked. It also let me write a **fixed version** of every page and test it again to prove the fixes work.

| File | What it is |
|------|------------|
| [`vuln_app.py`](vuln_app.py) | My test website. `python3 vuln_app.py` runs the vulnerable version; `--secure` runs the fixed version |
| [`attack_test.py`](attack_test.py) | Sends attack payloads to both versions and reports which attacks worked |
| [`wapiti_summary.py`](wapiti_summary.py) | Turns a Wapiti JSON report into a readable summary (an improved version of the lab's report script) |

```
python3 attack_test.py
```

> **Ethics:** The app only listens on `127.0.0.1` (my own laptop), so nothing outside my machine can reach it. You should never scan or attack a website you don't own or have written permission to test. Under the UK Computer Misuse Act 1990, unauthorised access is a criminal offence.

---

## The vulnerabilities I built in
| Page | Vulnerability | OWASP Top 10 (2021) |
|------|---------------|---------------------|
| `/search?q=` | Reflected XSS: the search term is put straight into the page | A03 Injection |
| `/guestbook` | Stored XSS: comments are saved and shown to everyone without escaping | A03 Injection |
| `/user?id=` | SQL injection: the ID is glued into the SQL query | A03 Injection |
| `/login` | SQL injection: lets you log in without a password | A03 / A07 Authentication Failures |
| `/user?id=` errors | Database errors shown to the user | A05 Security Misconfiguration |
| `/go?url=` | Open redirect: sends users to any site | A01 Broken Access Control |
| All pages | No CSP, X-Frame-Options or other security headers | A05 Security Misconfiguration |
| Session cookie | No `HttpOnly` or `SameSite` flag | A05 / A07 |

---

## Results

```
============================================================================================
Test                                            Vulnerable app      Secure app
============================================================================================
Reflected XSS                                   EXPLOITED           blocked
   payload: /search?q=<script>alert('XSS')</script>
Stored XSS                                      EXPLOITED           blocked
   payload: guestbook comment <img onerror=...>
SQL injection (data leak)                       EXPLOITED           blocked
   payload: /user?id=1 OR 1=1
SQL injection (login bypass)                    EXPLOITED           blocked
   payload: username: admin' --
Error message leak                              EXPLOITED           blocked
   payload: /user?id=1'
Open redirect                                   EXPLOITED           blocked
   payload: /go?url=https://evil-phishing.example
Missing security headers (CSP, X-Frame-Options) EXPLOITED           blocked
   payload: check response headers
Cookie without HttpOnly                         EXPLOITED           blocked
   payload: check Set-Cookie header
============================================================================================
Vulnerable app: 8/8 attacks worked
Secure app:     0/8 attacks worked
```

All 8 attacks worked against the vulnerable version, and all 8 were blocked by the fixed version.

---

## How each attack works, and how I fixed it

### 1. Cross-Site Scripting (XSS): reflected and stored
**Attack:** Searching for `<script>alert('XSS')</script>` made the page include that script, so the browser ran it. In a real attack, the script would steal the user's session cookie or show a fake login form. A victim only has to click a link with the payload in it. **Stored XSS** is worse: my guestbook comment `<img src=x onerror=alert(...)>` was saved, so it ran for *every* visitor who opened the page.

**Fix:** Escape all user input before putting it in HTML (`html.escape()`), so `<` becomes `&lt;` and is shown as text instead of run as code. As a second layer, a **Content Security Policy** header (`default-src 'self'`) tells the browser not to run inline scripts, even if escaping is missed somewhere.

### 2. SQL Injection
**Attack:** The vulnerable code builds the query like this:
```python
f"SELECT username, email FROM users WHERE id = {uid}"
```
Sending `1 OR 1=1` makes the condition always true, so it returned **every user's email** instead of one. On the login page, the username `admin' --` turns the query into:
```sql
SELECT username FROM users WHERE username = 'admin' --' AND password = '...'
```
`--` starts a comment in SQL, so the password check is ignored completely, and I logged in as admin without the password.

**Fix:** **Parameterised queries.** The input is sent separately from the SQL, so it can only ever be treated as data, never as code:
```python
db.execute("SELECT username, email FROM users WHERE id = ?", (uid,))
```
This is the same type of flaw (CVE-2023-34362) that Cl0p used against MOVEit, from my Week 1 case studies.

### 3. Error message leak
**Attack:** Sending `id=1'` broke the query, and the page showed the raw database error. This tells an attacker the database type and query structure, which helps them write better injections.

**Fix:** Show a generic "Something went wrong" message to users, and only log the details on the server.

### 4. Open redirect
**Attack:** `/go?url=https://evil-phishing.example` sent the user straight to the attacker's site. Because the link starts with the real site's address, people trust it, which makes it great for phishing.

**Fix:** Only allow redirects within the same site (paths with no domain). Anything external is blocked.

### 5. Missing security headers and cookie flags
**Problem:** The vulnerable version sends no security headers, and its session cookie has no `HttpOnly` flag, so JavaScript, including an attacker's XSS, can read it.

**Fix:** I added `Content-Security-Policy`, `X-Frame-Options: DENY` (stops clickjacking, where the site is hidden inside another page), `X-Content-Type-Options: nosniff` and `Referrer-Policy`. The cookie now uses `HttpOnly` and `SameSite=Strict`, which also helps against CSRF.

---

## How Wapiti fits in
Wapiti automates what my attack script does by hand. It crawls every link and form, then runs modules (`xss`, `sql`, `exec`, `file`, `redirect`, `csrf`, `http_headers`, `cookieflags` and more) that inject hundreds of payloads and look for signs of success, such as the payload appearing in the page, database errors or time delays. To scan my app:
```
pip3 install wapiti3
python3 vuln_app.py &
wapiti -u http://127.0.0.1:5000/ --scope folder --max-scan-time 300 -f json -o report.json
python3 wapiti_summary.py report.json
```
`--scope folder` stops it wandering onto other sites, and `--max-scan-time` puts a limit on how long it runs. My `wapiti_summary.py` groups the findings by type and severity, explains each one in plain English, and saves a simple HTML summary. The lab's script just displayed the raw report.

**Automated scanners vs manual testing:**
| Automated scanner (Wapiti) | Manual testing (my script) |
|---------------------------|----------------------------|
| Fast, covers every page | Slower, but targeted |
| Finds common, well-known flaws | Can test business logic, like "can user A see user B's data?" |
| False positives need checking by hand | You can confirm the exploit really works |
| Misses multi-step or logic flaws | Depends on the tester's skill |

Real penetration tests use both: a scanner for coverage, then a human to confirm findings and look for what the tool can't see.

---

## Problems I ran into
- **Choosing a safe target:** I didn't want to depend on a shared online lab, so I built my own app and made sure it only listens on `127.0.0.1`. Nothing outside my laptop can reach it, so the deliberately vulnerable code can't be attacked by anyone else.
- **Testing without a running server:** Starting the server in one window and attacking from another was awkward, so I used Flask's built-in **test client**, which sends requests straight to the app. That made the tests quick and repeatable.
- **Two versions without duplicating code:** I used one `--secure` switch, so each page has its vulnerable and fixed versions side by side, which makes the difference easy to see.
- **The secure version still gives a sensible response:** With parameterised queries, `id=1'` just returns no results instead of crashing, which is what should happen.

## Reflection
What surprised me most is how small the difference is between vulnerable and secure code. The SQL injection fix is literally changing `{uid}` to `?`. The XSS fix is wrapping the input in `escape()`. Yet the vulnerable version let me dump every user's email and log in as admin without a password. Almost every vulnerability came down to the same mistake: **trusting user input** and treating it as code instead of data. This was also the theme of Week 1's input validation and Week 2's `pickle` problem.

Building the target myself also changed how I see scanners. Because I knew exactly what was broken, I could check whether each attack really succeeded, rather than trusting a tool's report. I also used **defence in depth** again: escaping input *and* a CSP header, parameterised queries *and* hiding error messages. If one layer is missed, the next one still protects the user.

The ethics side matters a lot for the career I want. The only real difference between a penetration tester and a criminal is permission. That's why I tested only my own app on my own machine. In a real job, every test needs a signed scope agreement first.

**Next steps:** Run Wapiti against both versions and compare its findings with my manual results, to see which vulnerabilities the scanner catches and which it misses. Then try OWASP ZAP and Burp Suite, which are the tools used in industry.
