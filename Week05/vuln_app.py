# vuln_app.py
# A small, deliberately vulnerable web app to practise scanning on - my own
# target instead of an online one, so I have full permission to test it.
#
#   python3 vuln_app.py            -> VULNERABLE version on http://127.0.0.1:5000
#   python3 vuln_app.py --secure   -> FIXED version, same pages, for comparison
#
# It only listens on 127.0.0.1, so nothing outside this laptop can reach it.

import sqlite3
import sys
from html import escape
from urllib.parse import urlparse

from flask import Flask, make_response, redirect, request

SECURE = "--secure" in sys.argv
app = Flask(__name__)
comments = []  # guestbook storage

db = sqlite3.connect(":memory:", check_same_thread=False)
db.executescript("""
    CREATE TABLE users (id INTEGER, username TEXT, password TEXT, email TEXT);
    INSERT INTO users VALUES (1, 'alice', 'alice123', 'alice@example.com');
    INSERT INTO users VALUES (2, 'bob',   'hunter2',  'bob@example.com');
    INSERT INTO users VALUES (3, 'admin', 'Sup3rS3cret', 'admin@example.com');
""")


def page(body):
    mode = "SECURE" if SECURE else "VULNERABLE"
    return f"""<html><head><title>Week 5 test app</title></head><body>
    <p><b>Mode: {mode}</b> | <a href="/">Home</a> | <a href="/search?q=test">Search</a> |
    <a href="/user?id=1">User profile</a> | <a href="/login">Login</a> |
    <a href="/guestbook">Guestbook</a> | <a href="/go?url=/">Redirect</a></p>
    {body}</body></html>"""


def clean(text):
    return escape(text) if SECURE else text


@app.after_request
def headers(resp):
    if SECURE:
        resp.headers["Content-Security-Policy"] = "default-src 'self'"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
    return resp


@app.route("/")
def home():
    resp = make_response(page("""<h1>Welcome</h1>
        <form action="/search"><input name="q"><button>Search</button></form>"""))
    # Session cookie: the vulnerable version leaves off HttpOnly and SameSite
    if SECURE:
        resp.set_cookie("session", "abc123", httponly=True, samesite="Strict")
    else:
        resp.set_cookie("session", "abc123")
    return resp


@app.route("/search")
def search():
    q = request.args.get("q", "")
    # Reflected XSS: input is put straight into the page
    return page(f"<h1>Results for: {clean(q)}</h1><p>No results found.</p>")


@app.route("/user")
def user():
    uid = request.args.get("id", "1")
    try:
        if SECURE:
            rows = db.execute("SELECT username, email FROM users WHERE id = ?", (uid,)).fetchall()
        else:
            # SQL injection: input is glued into the query
            rows = db.execute(f"SELECT username, email FROM users WHERE id = {uid}").fetchall()
    except sqlite3.Error as e:
        if SECURE:
            return page("<p>Something went wrong.</p>"), 400
        return page(f"<p>Database error: {e}</p>"), 500  # leaks error details
    return page("<h1>Profile</h1>" + "".join(f"<p>{clean(u)} - {clean(m)}</p>" for u, m in rows))


@app.route("/login", methods=["GET", "POST"])
def login():
    msg = ""
    if request.method == "POST":
        u, p = request.form.get("username", ""), request.form.get("password", "")
        try:
            if SECURE:
                row = db.execute("SELECT username FROM users WHERE username = ? AND password = ?",
                                 (u, p)).fetchone()
            else:
                row = db.execute(f"SELECT username FROM users WHERE username = '{u}' "
                                 f"AND password = '{p}'").fetchone()
            msg = f"Logged in as {clean(row[0])}" if row else "Invalid login"
        except sqlite3.Error as e:
            msg = "Invalid login" if SECURE else f"Database error: {e}"
    return page(f"""<h1>Login</h1><p>{msg}</p>
        <form method="post"><input name="username"><input name="password" type="password">
        <button>Log in</button></form>""")


@app.route("/guestbook", methods=["GET", "POST"])
def guestbook():
    if request.method == "POST":
        comments.append(request.form.get("comment", "")[:500])
    # Stored XSS: saved comments are shown to every visitor without escaping
    listing = "".join(f"<li>{clean(c)}</li>" for c in comments[-20:])
    return page(f"""<h1>Guestbook</h1><ul>{listing}</ul>
        <form method="post"><input name="comment"><button>Post</button></form>""")


@app.route("/go")
def go():
    url = request.args.get("url", "/")
    # Open redirect: sends users anywhere, including phishing sites
    if SECURE and urlparse(url).netloc:
        return page("<p>External redirects are not allowed.</p>"), 400
    return redirect(url)


if __name__ == "__main__":
    print(f"Starting {'SECURE' if SECURE else 'VULNERABLE'} app on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
