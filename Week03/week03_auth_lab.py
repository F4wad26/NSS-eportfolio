# week03_auth_lab.py
# Week 3 - Authentication and Access Control
# Runs all 6 sections of the lab in order. Run with:  python3 week03_auth_lab.py
#
# Needs: pip3 install bcrypt pyotp qrcode pillow

import hashlib
import math
import os
import string
import time

import bcrypt
import pyotp
import qrcode


def heading(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


# ---------------------------------------------------------------------------
# SECTION 1 - Password strength analysis
# ---------------------------------------------------------------------------
COMMON_PASSWORDS = {"password", "123456", "123456789", "qwerty", "abc123",
                    "password1", "111111", "letmein", "admin", "welcome"}


def analyse_password(password):
    score = 0
    feedback = []

    # Length
    if len(password) >= 8:
        score += 1
    else:
        feedback.append("use at least 8 characters")
    if len(password) >= 12:
        score += 1
    else:
        feedback.append("12+ characters is better")

    # Character variety - also builds the pool size for entropy
    pool = 0
    checks = [
        (any(c.islower() for c in password), 26, "add lowercase letters"),
        (any(c.isupper() for c in password), 26, "add uppercase letters"),
        (any(c.isdigit() for c in password), 10, "add numbers"),
        (any(c in string.punctuation for c in password), len(string.punctuation), "add symbols"),
    ]
    for present, size, tip in checks:
        if present:
            score += 1
            pool += size
        else:
            feedback.append(tip)

    # Common password check
    if password.lower() in COMMON_PASSWORDS:
        score = 0
        feedback.insert(0, "this is a very common password")

    # Entropy = length * log2(pool size)
    entropy = len(password) * math.log2(pool) if pool else 0

    if score >= 5 and entropy >= 60:
        rating = "Strong"
    elif score >= 4:
        rating = "Moderate"
    else:
        rating = "Weak"

    return {"score": score, "entropy": round(entropy, 1), "rating": rating, "feedback": feedback}


def section1():
    heading("SECTION 1 - Password Strength Analysis")
    tests = ["password", "Pass123", "MyP@ssw0rd", "CorrectHorseBatteryStaple",
             "asdfghjkl", "Tr0ub4dor&3", "blue-Kettle-river-42"]
    print(f"{'Password':<27}{'Score':<7}{'Entropy':<10}{'Rating':<10}Feedback")
    for pw in tests:
        r = analyse_password(pw)
        print(f"{pw:<27}{r['score']:<7}{r['entropy']:<10}{r['rating']:<10}{', '.join(r['feedback']) or '-'}")


# ---------------------------------------------------------------------------
# SECTION 2 - Hashing: MD5 vs SHA-256 vs bcrypt
# ---------------------------------------------------------------------------
def hash_md5(password):
    return hashlib.md5(password.encode()).hexdigest()


def hash_sha256(password):
    return hashlib.sha256(password.encode()).hexdigest()


def hash_bcrypt(password, rounds=12):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=rounds))


def verify_bcrypt(password, stored_hash):
    # bcrypt reads the salt and work factor out of the stored hash itself
    return bcrypt.checkpw(password.encode(), stored_hash)


def section2():
    heading("SECTION 2 - Hashing: MD5 vs SHA-256 vs bcrypt")
    pw = "MySecretPassword"
    print("Password:", pw)
    print("MD5:     ", hash_md5(pw))
    print("SHA-256: ", hash_sha256(pw))
    stored = hash_bcrypt(pw)
    print("bcrypt:  ", stored.decode())
    print("          $2b$ = version | 12$ = work factor | next 22 chars = salt | rest = hash")
    print("Verify correct password:", verify_bcrypt(pw, stored))
    print("Verify wrong password:  ", verify_bcrypt("wrongpassword", stored))

    # Timing comparison - why speed matters
    n = 100_000
    start = time.perf_counter()
    for i in range(n):
        hash_sha256(f"guess{i}")
    sha_rate = n / (time.perf_counter() - start)

    start = time.perf_counter()
    for i in range(5):
        hash_bcrypt(f"guess{i}")
    bcrypt_time = (time.perf_counter() - start) / 5

    print(f"\nSHA-256 speed: about {sha_rate:,.0f} hashes per second on this laptop")
    print(f"bcrypt speed:  about {1 / bcrypt_time:,.1f} hashes per second ({bcrypt_time * 1000:.0f} ms each)")
    print(f"bcrypt is roughly {sha_rate * bcrypt_time:,.0f}x slower - which is the whole point")

    # Work factor - each +1 doubles the time
    print("\nbcrypt work factor vs time:")
    for rounds in (10, 11, 12, 13):
        start = time.perf_counter()
        hash_bcrypt(pw, rounds)
        print(f"  rounds={rounds}: {(time.perf_counter() - start) * 1000:.0f} ms")


# ---------------------------------------------------------------------------
# SECTION 3 - Salt and pepper
# ---------------------------------------------------------------------------
# In a real app the pepper would come from an environment variable, not the code
PEPPER = os.environ.get("APP_PEPPER", "s3cr3t-pepper-kept-out-of-the-database")


def hash_with_salt(password, salt=None):
    salt = salt or os.urandom(16).hex()
    return salt, hashlib.sha256((salt + password).encode()).hexdigest()


def hash_with_salt_and_pepper(password, salt=None):
    salt = salt or os.urandom(16).hex()
    return salt, hashlib.sha256((salt + password + PEPPER).encode()).hexdigest()


def section3():
    heading("SECTION 3 - Salt and Pepper")
    pw = "user123password"

    print("1. No salt (same password twice):")
    print("   ", hash_sha256(pw))
    print("   ", hash_sha256(pw), " <- identical, rainbow table works")

    print("\n2. With salt (same password twice):")
    for _ in range(2):
        salt, h = hash_with_salt(pw)
        print(f"    salt={salt[:12]}...  hash={h[:32]}...")
    print("    Different every time, so a precomputed table is useless")

    print("\n3. Salt + pepper:")
    salt, h = hash_with_salt_and_pepper(pw)
    print(f"    salt={salt[:12]}...  hash={h[:32]}...")

    # Show the pepper protecting a stolen database
    print("\n    Attacker has stolen the salt and hash, and guesses the right password...")
    _, guess_without_pepper = hash_with_salt(pw, salt)
    print("    Without knowing the pepper - match?", guess_without_pepper == h)
    _, guess_with_pepper = hash_with_salt_and_pepper(pw, salt)
    print("    If they also steal the pepper - match?", guess_with_pepper == h)


# ---------------------------------------------------------------------------
# SECTION 4 - TOTP two-factor authentication
# ---------------------------------------------------------------------------
class TOTPAuthenticator:
    def __init__(self, secret=None):
        self.secret = secret or pyotp.random_base32()
        self.totp = pyotp.TOTP(self.secret)

    def provisioning_uri(self, username, issuer="NSS Week 3 Lab"):
        return self.totp.provisioning_uri(name=username, issuer_name=issuer)

    def save_qr(self, username, filename="totp_qr.png"):
        qrcode.make(self.provisioning_uri(username)).save(filename)
        return filename

    def current_code(self):
        return self.totp.now()

    def verify(self, code):
        # valid_window=1 allows one 30-second step either side for clock drift
        return self.totp.verify(code, valid_window=1)


def section4():
    heading("SECTION 4 - TOTP Two-Factor Authentication")
    auth = TOTPAuthenticator()
    print("Secret key:      ", auth.secret)
    print("Provisioning URI:", auth.provisioning_uri("fawad@example.com"))
    print("QR code saved to:", auth.save_qr("fawad@example.com"), "- scan it with Google Authenticator")

    code = auth.current_code()
    seconds_left = 30 - int(time.time()) % 30
    print(f"\nCurrent code: {code}  (changes in {seconds_left}s)")
    print("Verify current code:", auth.verify(code))
    print("Verify '000000':    ", auth.verify("000000"))

    # A code from 2 minutes ago should be rejected
    old_code = auth.totp.at(time.time() - 120)
    print(f"Verify code from 2 minutes ago ({old_code}):", auth.verify(old_code))


# ---------------------------------------------------------------------------
# SECTION 5 - Brute force / dictionary attack (challenge)
# ---------------------------------------------------------------------------
WORDLIST = ["123456", "password1", "qwerty", "letmein", "admin", "welcome",
            "monkey", "dragon", "football", "iloveyou", "sunshine", "password"]


def dictionary_attack(target_hash, hash_type):
    start = time.perf_counter()
    for attempt, guess in enumerate(WORDLIST, 1):
        if hash_type == "md5":
            found = hash_md5(guess) == target_hash
        elif hash_type == "sha256":
            found = hash_sha256(guess) == target_hash
        elif hash_type == "bcrypt":
            found = bcrypt.checkpw(guess.encode(), target_hash)
        if found:
            elapsed = (time.perf_counter() - start) * 1000
            print(f"  [{hash_type:<6}] CRACKED: '{guess}' after {attempt} guesses in {elapsed:.2f} ms")
            return guess
    print(f"  [{hash_type:<6}] not found in wordlist")
    return None


def section5():
    heading("SECTION 5 - Dictionary Attack Simulation")
    print(f"Wordlist has {len(WORDLIST)} passwords. Target password: 'password'\n")
    dictionary_attack(hash_md5("password"), "md5")
    dictionary_attack(hash_sha256("password"), "sha256")
    start = time.perf_counter()
    dictionary_attack(hash_bcrypt("password"), "bcrypt")
    per_bcrypt = (time.perf_counter() - start) / len(WORDLIST)

    # Scale it up to a real wordlist (rockyou.txt has ~14 million passwords)
    rockyou = 14_000_000
    print(f"\nA real wordlist like rockyou.txt has ~{rockyou:,} passwords.")
    print(f"  MD5/SHA-256: done in seconds")
    print(f"  bcrypt:      ~{rockyou * per_bcrypt / 86400:,.0f} days on one CPU - for ONE user's hash")

    print("\nA strong password not in any list:")
    dictionary_attack(hash_md5("blue-Kettle-river-42"), "md5")


# ---------------------------------------------------------------------------
# SECTION 6 - Complete authentication system
# ---------------------------------------------------------------------------
class AuthSystem:
    MAX_ATTEMPTS = 5

    def __init__(self):
        self.users = {}  # mock database

    def register_user(self, username, password):
        if username in self.users:
            return False, "username already taken"
        result = analyse_password(password)
        if result["rating"] == "Weak":
            return False, f"password too weak ({', '.join(result['feedback'])})"
        totp = TOTPAuthenticator()
        self.users[username] = {
            "password_hash": hash_bcrypt(password),
            "totp_secret": totp.secret,
            "failed_attempts": 0,
        }
        return True, "registered - set up your authenticator app with the secret"

    def authenticate(self, username, password, totp_code):
        user = self.users.get(username)
        # Same message for unknown user and wrong password, so attackers can't
        # find out which usernames exist
        if user is None:
            return False, "invalid username or password"
        if user["failed_attempts"] >= self.MAX_ATTEMPTS:
            return False, "account locked after too many failed attempts"
        if not verify_bcrypt(password, user["password_hash"]):
            user["failed_attempts"] += 1
            return False, "invalid username or password"
        if not TOTPAuthenticator(user["totp_secret"]).verify(totp_code):
            user["failed_attempts"] += 1
            return False, "invalid 2FA code"
        user["failed_attempts"] = 0
        return True, "login successful"


def section6():
    heading("SECTION 6 - Complete Authentication System")
    system = AuthSystem()

    print("Registration:")
    for username, pw in [("alice", "password"), ("alice", "Pass123"),
                         ("alice", "Blue-Kettle-River-42!"), ("alice", "Another-Str0ng-Pass!")]:
        ok, msg = system.register_user(username, pw)
        print(f"  register({username}, {pw!r}): {'OK' if ok else 'REJECTED'} - {msg}")

    stored = system.users["alice"]
    print("\nWhat the database stores for alice:")
    print("  password_hash:", stored["password_hash"].decode())
    print("  totp_secret:  ", stored["totp_secret"])
    print("  (no plaintext password anywhere)")

    good_code = TOTPAuthenticator(stored["totp_secret"]).current_code()
    print("\nLogin attempts:")
    tests = [
        ("bob", "whatever", good_code, "unknown user"),
        ("alice", "wrong-password", good_code, "wrong password"),
        ("alice", "Blue-Kettle-River-42!", "123456", "right password, wrong 2FA code"),
        ("alice", "Blue-Kettle-River-42!", good_code, "everything correct"),
    ]
    for user, pw, code, label in tests:
        ok, msg = system.authenticate(user, pw, code)
        print(f"  {label:<32} -> {'SUCCESS' if ok else 'FAILED'}: {msg}")

    print("\nBrute-force protection (6 wrong passwords in a row):")
    for i in range(1, 7):
        ok, msg = system.authenticate("alice", f"guess{i}", good_code)
        print(f"  attempt {i}: {msg}")
    ok, msg = system.authenticate("alice", "Blue-Kettle-River-42!", good_code)
    print(f"  correct password now: {msg}")


if __name__ == "__main__":
    section1()
    section2()
    section3()
    section4()
    section5()
    section6()
    print("\nDone.")
