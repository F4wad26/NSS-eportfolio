# attack_test.py
# Manually tests vuln_app.py for each vulnerability, in both modes, and shows
# whether the attack worked. No server or extra installs needed - it uses
# Flask's built-in test client.
#   python3 attack_test.py

import importlib.util
import sys
import warnings

warnings.filterwarnings("ignore")


def load_app(secure):
    sys.argv = ["vuln_app.py"] + (["--secure"] if secure else [])
    spec = importlib.util.spec_from_file_location(f"app{secure}", "vuln_app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app.test_client()


def run_tests(c):
    results = []

    r = c.get("/search?q=<script>alert('XSS')</script>")
    results.append(("Reflected XSS", "/search?q=<script>alert('XSS')</script>",
                    b"<script>alert('XSS')</script>" in r.data))

    c.post("/guestbook", data={"comment": "<img src=x onerror=alert('stored')>"})
    r = c.get("/guestbook")
    results.append(("Stored XSS", "guestbook comment <img onerror=...>",
                    b"<img src=x onerror=" in r.data))

    r = c.get("/user?id=1 OR 1=1")
    results.append(("SQL injection (data leak)", "/user?id=1 OR 1=1",
                    r.data.count(b"@example.com") > 1))

    r = c.post("/login", data={"username": "admin' --", "password": "anything"})
    results.append(("SQL injection (login bypass)", "username: admin' --",
                    b"Logged in as admin" in r.data))

    r = c.get("/user?id=1'")
    results.append(("Error message leak", "/user?id=1'",
                    b"Database error" in r.data))

    r = c.get("/go?url=https://evil-phishing.example")
    results.append(("Open redirect", "/go?url=https://evil-phishing.example",
                    r.status_code in (301, 302) and "evil" in (r.headers.get("Location") or "")))

    r = c.get("/")
    results.append(("Missing security headers (CSP, X-Frame-Options)", "check response headers",
                    "Content-Security-Policy" not in r.headers))
    results.append(("Cookie without HttpOnly", "check Set-Cookie header",
                    "HttpOnly" not in (r.headers.get("Set-Cookie") or "")))
    return results


vulnerable = run_tests(load_app(secure=False))
secure = run_tests(load_app(secure=True))

print("=" * 92)
print(f"{'Test':<48}{'Vulnerable app':<20}{'Secure app'}")
print("=" * 92)
for (name, payload, v_hit), (_, _, s_hit) in zip(vulnerable, secure):
    print(f"{name:<48}{'EXPLOITED' if v_hit else 'blocked':<20}{'EXPLOITED' if s_hit else 'blocked'}")
    print(f"   payload: {payload}")
print("=" * 92)
print(f"Vulnerable app: {sum(v for *_, v in vulnerable)}/{len(vulnerable)} attacks worked")
print(f"Secure app:     {sum(s for *_, s in secure)}/{len(secure)} attacks worked")
