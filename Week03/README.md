# Week 3 – Authentication and Access Control

## What this week was about
This week was about how websites should handle logins properly. Just checking a password isn't enough. I built up a full login system step by step in Python: checking password strength, storing passwords safely with hashing, adding salt and pepper, two-factor authentication (2FA) with TOTP, and simulating a brute-force attack to show why all of this matters.

All six sections are in one script, [`week03_auth_lab.py`](week03_auth_lab.py), and it runs them in order. To install the libraries and run it:
```
pip3 install bcrypt pyotp qrcode pillow
python3 week03_auth_lab.py
```

| File | What it is |
|------|------------|
| [`week03_auth_lab.py`](week03_auth_lab.py) | All 6 sections of the lab |
| `totp_qr.png` | QR code the script makes for the authenticator app |

---



week 3 quiz screenshot - <img width="1053" height="745" alt="image" src="https://github.com/user-attachments/assets/9beb0ac5-3275-4dec-8c1c-6ece37dd30af" />


## Section 1 – Password Strength Analysis
I wrote a "password meter" that gives points for length (8+ and 12+ characters) and for each type of character used (lowercase, uppercase, numbers, symbols). It also checks against a list of common passwords and works out the **entropy**: `length × log2(pool size)`. The pool size is how many possible characters there are. For example, lowercase only gives 26, and adding uppercase, numbers and symbols gives 94.

![Uploading Screenshot 2026-12-06 at 01.14.06.png…]()
<img width="949" height="146" alt="Screenshot 2026-12-06 at 01 05 12" src="https://github.com/user-attachments/assets/861fc5bd-e814-403e-b465-fe4740114bca" />
: Section 1 output

**Pass123 vs MyP@ssw0rd:** `Pass123` is only 7 characters with no symbols, so its entropy is around 42 bits. `MyP@ssw0rd` is longer and uses all four character types, which gives about 65 bits. Every extra bit doubles the number of guesses needed.

**Limitations I found:** The checker can be fooled both ways.
- `MyP@ssw0rd` is rated **Strong**, but it's just "MyPassword" with obvious swaps (a → @, o → 0). Cracking tools try these swaps automatically, so it's actually weak.
- `CorrectHorseBatteryStaple` only gets **Moderate** because it has no numbers or symbols. With 25 characters, though, it's far harder to crack than `MyP@ssw0rd`.
- `asdfghjkl` is a keyboard pattern that the checker doesn't spot.

Counting character types doesn't measure how *predictable* a password is. Better checkers, like zxcvbn, look for dictionary words, patterns and leaked passwords. This is also why the NCSC recommends three random words rather than complexity rules.

---

## Section 2 – Don't Store Passwords, Store Hashes
A hash is one-way: you can turn a password into a hash, but not the other way round. When someone logs in, you hash what they typed and compare it to the stored hash.

<img width="410" height="225" alt="Screenshot 2026-12-06 at 00 25 29" src="https://github.com/user-attachments/assets/ebaaa20d-e8f3-440c-9db1-a53e1995fc35" />
 Section 2 output

- **MD5 and SHA-256** give short, fixed strings, and they're very fast. On my laptop SHA-256 did around a million or more hashes per second.
- **bcrypt** looks like `$2b$12$...`. That one string holds the version (`2b`), the work factor (`12`), the salt (the next 22 characters) and the hash. That's why it doesn't need a separate salt column in the database.
- bcrypt was thousands of times slower than SHA-256. Each +1 to the work factor **doubles** the time, so it can be made slower as computers get faster.

**Why is fast bad for passwords?** If an attacker steals the database, they can try guesses as fast as the hash runs. Fast is good for checking whether a file has been changed, but bad for passwords. With bcrypt taking about a quarter of a second per guess, a big attack becomes impractical, and a normal user logging in won't notice the delay.

---

## Section 3 – Salt and Pepper
<img width="1030" height="248" alt="image" src="https://github.com/user-attachments/assets/bbc632d2-9287-425e-89b0-75f09e6ca5be" />
: Section 3 output

1. **No salt:** Hashing `user123password` twice gives the exact same hash. So an attacker can use a **rainbow table** (a huge precomputed list of password → hash) and look passwords up instantly. If two users share a password, they also share a hash.
2. **With salt:** A random salt is added to each password before hashing, so the same password gives a completely different hash each time. Rainbow tables stop working, and each password has to be attacked separately.
3. **With pepper:** A pepper is a secret added to every password, but it's kept in the app's config, **not** in the database. My demo shows that even an attacker who steals the salt and hash, and guesses the right password, doesn't get a match without the pepper.

| If the attacker steals the database and you used... | What they can do |
|--------------------------------------------------|------------------|
| SHA-256, no salt | Look up every hash in a rainbow table, instantly |
| SHA-256 + unique salt | Has to brute-force each user one by one: slower, but still fast with SHA-256 |
| SHA-256 + salt + pepper | Can't start cracking until they also steal the pepper from the server |
| bcrypt | Salted automatically, and every guess is deliberately slow |

---

## Section 4 – Two-Factor Authentication (TOTP)
TOTP adds "something you have" (your phone) on top of "something you know" (your password). The server and the phone share a secret key. Every 30 seconds, both use the key and the current time to work out the same 6-digit code.
<img width="1202" height="135" alt="image" src="https://github.com/user-attachments/assets/eb6561bc-c608-4832-a033-de9072c41962" />

The script makes a QR code (`totp_qr.png`). I scanned it with an authenticator app, and the codes on my phone matched the ones the script printed. It also shows that a wrong code and a code from 2 minutes ago are both rejected. I set `valid_window=1` so a code from the previous or next 30 seconds is still accepted, in case the phone's clock is slightly off.

**Why is TOTP better than SMS codes?** Text messages can be intercepted, and attackers can take over your phone number with a **SIM swap**, by convincing the phone company to move your number to their SIM. TOTP codes are generated on the phone itself, so nothing is sent over the network that could be stolen. TOTP can still be phished, though, if someone types the code into a fake site. Hardware keys and passkeys protect against that.

---

## Section 5 – Dictionary Attack Simulation (Challenge)
I wrote a dictionary attack that hashes each word in a wordlist and compares it to the stolen hash.

<img width="490" height="175" alt="image" src="https://github.com/user-attachments/assets/2f8ec00e-5a59-4a12-8638-684f46593a69" />
: Section 5 output

- MD5 and SHA-256 hashes of `password` were cracked in **fractions of a millisecond**.
- The lab says not to bother attacking bcrypt, but I tried it anyway to measure the difference. Even with only 12 guesses it took a noticeable amount of time.
- Scaling up to a real wordlist like **rockyou.txt** (about 14 million leaked passwords), MD5 would take seconds, but bcrypt would take **weeks on one CPU, for a single user's hash**.
- A strong password that isn't in any list wasn't found at all. A dictionary attack only works if the password is in the dictionary.

---

## Section 6 – Complete Authentication System
The `AuthSystem` class brings everything together:
- **Register:** It rejects weak passwords using the Section 1 checker, hashes the password with bcrypt (which salts it automatically), creates a TOTP secret, and stores only the hash and the secret, never the password itself.
- **Log in:** It checks the user exists, checks the password with bcrypt, then checks the 2FA code.

I added two extra features that weren't in the lab:
- **Same error message** for "user doesn't exist" and "wrong password". Otherwise an attacker could work out which usernames are real (user enumeration).
- **Account lockout** after 5 failed attempts. This stops online brute-force attacks, where someone keeps trying passwords on the login page itself.

<img width="1197" height="379" alt="image" src="https://github.com/user-attachments/assets/a73228fb-c987-4e65-b4ad-d81e72491a44" />
: Section 6 output


## Problems I ran into
- **Installing the libraries:** `pip3 install bcrypt pyotp qrcode pillow` needed to run before the script would work.
- **bcrypt needs bytes:** bcrypt only works with bytes, not normal strings, so I had to use `.encode()` on the password. The stored hash also comes back as bytes, so I used `.decode()` to print it.
- **TOTP timing:** Sometimes the code changed while I was comparing it with my phone, because codes only last 30 seconds. That's why the script prints how many seconds are left, and why `valid_window=1` matters in real systems.
- **Lockout trade-off:** Locking an account after 5 tries stops brute force, but it means an attacker could lock *other people* out on purpose by typing wrong passwords for them. Real systems often use a temporary lockout or slow down repeated attempts instead.

## Reflection
The biggest thing I learned this week is that being slow can be a security feature. I'd always assumed faster is better, but for passwords, MD5 and SHA-256 being fast is exactly the problem. Seeing SHA-256 do over a million hashes a second, compared with bcrypt's handful, made it obvious why a leaked database hashed with MD5 is basically a leaked list of passwords.

The password checker showed me how hard it is to measure password strength. `MyP@ssw0rd` scored Strong, and `CorrectHorseBatteryStaple` scored lower, even though the second one is much harder to crack. Rules based on character types reward the predictable swaps that attackers try first. This links back to Week 1, where `Pa$$word123` passed every rule.

The layers also fit together as **defence in depth**. Hashing protects passwords if the database leaks, salt stops rainbow tables, pepper protects even if the database is stolen, bcrypt slows down cracking, 2FA protects you even if your password is cracked, and lockout stops guessing on the live login page. No single one is enough on its own. In my old security officer job it was similar: an ID check at the door, a keycard, then CCTV. Each layer catches what the last one missed.

**Next steps:** Try Argon2, the newer recommended algorithm, which also uses a lot of memory to slow down GPU cracking. Also replace my simple checker with zxcvbn, and check passwords against the Have I Been Pwned breached-password list.
