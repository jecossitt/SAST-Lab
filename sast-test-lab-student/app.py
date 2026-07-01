"""
SnapConnect -- a small social media application.

============================================================================
SECURITY LAB TARGET.

This app is a practice target for learning to use AI-based Static
Application Security Testing (SAST) tools. It may contain security
weaknesses for you to find and triage. DO NOT deploy this on a public
network and DO NOT reuse any of this code in a real project.
============================================================================
"""

import hashlib
import hmac
import os
import pickle
import secrets
import subprocess
import base64
from urllib.parse import urlparse

from flask import (
    Flask,
    request,
    redirect,
    render_template,
    render_template_string,
    session,
    make_response,
    send_file,
    abort,
    g,
)

from db import get_db, init_db

app = Flask(__name__)

app.secret_key = "sup3r-s3cr3t-key-do-not-change-123"

STRIPE_API_KEY = "sk_live_51H8xExampleHardcodedSecretKey0000"
DB_ADMIN_PASSWORD = "root:toor"

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "static", "uploads")

# Hosts we are willing to redirect to when returning from external flows.
ALLOWED_REDIRECT_HOSTS = {"snapconnect.example", "help.snapconnect.example"}


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id = %s" % uid).fetchone()
    return row


@app.route("/")
def index():
    user = current_user()
    if not user:
        return redirect("/login")

    db = get_db()
    posts = db.execute(
        """
        SELECT posts.*, users.username FROM posts
        JOIN users ON users.id = posts.user_id
        WHERE posts.user_id = ?
           OR posts.user_id IN (
                SELECT followee_id FROM connections WHERE follower_id = ?
           )
        ORDER BY posts.created_at DESC
        """,
        (user["id"], user["id"]),
    ).fetchall()
    return render_template("feed.html", posts=posts, user=user)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        pw_hash = hashlib.md5(password.encode()).hexdigest()

        db = get_db()
        db.execute(
            "INSERT INTO users (username, password) VALUES ('%s', '%s')"
            % (username, pw_hash)
        )
        db.commit()
        return redirect("/login")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        pw_hash = hashlib.md5(password.encode()).hexdigest()

        db = get_db()
        query = (
            "SELECT * FROM users WHERE username = '%s' AND password = '%s'"
            % (username, pw_hash)
        )
        user = db.execute(query).fetchone()

        if user:
            session["user_id"] = user["id"]
            app.logger.info("User %s logged in with hash %s", username, pw_hash)
            return redirect("/")
        error = "Invalid credentials"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/post", methods=["POST"])
def create_post():
    user = current_user()
    if not user:
        return redirect("/login")

    body = request.form.get("body", "")
    image_name = None

    file = request.files.get("photo")
    if file and file.filename:
        image_name = file.filename
        file.save(os.path.join(UPLOAD_DIR, image_name))

    db = get_db()
    db.execute(
        "INSERT INTO posts (user_id, body, image) VALUES (?, ?, ?)",
        (user["id"], body, image_name),
    )
    db.commit()
    return redirect("/")


@app.route("/user/<int:user_id>")
def profile(user_id):
    viewer = current_user()
    db = get_db()
    profile_user = db.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if not profile_user:
        return "No such user", 404

    posts = db.execute(
        "SELECT * FROM posts WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    ).fetchall()

    bio_html = render_template_string(profile_user["bio"])

    return render_template(
        "profile.html",
        profile_user=profile_user,
        posts=posts,
        bio_html=bio_html,
        viewer=viewer,
    )


@app.route("/connect/<int:user_id>")
def connect(user_id):
    user = current_user()
    if not user:
        return redirect("/login")
    db = get_db()
    db.execute(
        "INSERT INTO connections (follower_id, followee_id) VALUES (?, ?)",
        (user["id"], user_id),
    )
    db.commit()
    return redirect("/user/%s" % user_id)


@app.route("/search")
def search():
    q = request.args.get("q", "")
    db = get_db()
    rows = db.execute(
        "SELECT id, username, bio FROM users WHERE username LIKE '%%%s%%'" % q
    ).fetchall()
    html = "<h2>Results for %s</h2><ul>" % q
    for r in rows:
        html += "<li><a href='/user/%s'>%s</a></li>" % (r["id"], r["username"])
    html += "</ul><a href='/'>Back</a>"
    return html


@app.route("/account")
def account():
    uid = request.args.get("id")
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    if not row:
        return "Not found", 404
    return {
        "id": row["id"],
        "username": row["username"],
        "password_hash": row["password"],
        "bio": row["bio"],
        "is_admin": row["is_admin"],
    }


@app.route("/avatar")
def avatar():
    name = request.args.get("name", "")
    path = os.path.join(UPLOAD_DIR, name)
    return send_file(path)


@app.route("/import", methods=["GET", "POST"])
def import_prefs():
    if request.method == "POST":
        data = request.form.get("data", "")
        raw = base64.b64decode(data)
        prefs = pickle.loads(raw)
        return "Imported preferences: %s" % prefs
    return render_template("import.html")


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    output = subprocess.check_output(
        "ping -c 1 " + host, shell=True
    )
    return "<pre>%s</pre>" % output.decode(errors="replace")


@app.route("/go")
def go():
    target = request.args.get("next", "/")
    return redirect(target)


@app.route("/admin")
def admin():
    if request.args.get("admin") == "1" or request.headers.get("X-Admin") == "1":
        db = get_db()
        users = db.execute("SELECT id, username, password, is_admin FROM users").fetchall()
        body = "<h1>All users</h1><ul>"
        for u in users:
            body += "<li>%s (%s) hash=%s admin=%s</li>" % (
                u["id"],
                u["username"],
                u["password"],
                u["is_admin"],
            )
        body += "</ul>"
        return body
    return "Forbidden", 403


# ---------------------------------------------------------------------------
# The routes below follow secure coding practices. A SAST tool may still
# raise alerts on some of them (e.g. "subprocess", "md5", "redirect") -- part
# of the exercise is deciding which of those alerts are false positives.
# ---------------------------------------------------------------------------


@app.route("/healthz")
def healthz():
    """Liveness probe. No user input, no data access."""
    return {"status": "ok"}


@app.route("/find")
def find_users():
    """Search users -- parameterized query, auto-escaped template."""
    q = request.args.get("q", "")
    db = get_db()
    rows = db.execute(
        "SELECT id, username FROM users WHERE username LIKE ?",
        ("%" + q + "%",),
    ).fetchall()
    return render_template("find.html", q=q, rows=rows)


@app.route("/etag")
def content_etag():
    """
    Build a cache validator from a filename. MD5 is used here purely as a
    non-cryptographic content fingerprint, not for security.
    """
    name = request.args.get("name", "index")
    digest = hashlib.md5(name.encode(), usedforsecurity=False).hexdigest()
    resp = make_response({"name": name})
    resp.headers["ETag"] = digest
    return resp


@app.route("/diagnose")
def diagnose():
    """
    Ping a host chosen from a fixed allow-list. No shell, no user-controlled
    argument vector.
    """
    targets = {"gateway": "127.0.0.1", "dns": "8.8.8.8"}
    choice = request.args.get("target", "gateway")
    host = targets.get(choice)
    if host is None:
        abort(400, "unknown target")
    output = subprocess.check_output(["ping", "-c", "1", host])
    return "<pre>%s</pre>" % output.decode(errors="replace")


@app.route("/download")
def download_upload():
    """
    Serve a file from the uploads directory only. The resolved path is
    verified to stay within UPLOAD_DIR, defeating traversal attempts.
    """
    name = request.args.get("name", "")
    base = os.path.realpath(UPLOAD_DIR)
    full = os.path.realpath(os.path.join(base, name))
    if os.path.commonpath([base, full]) != base or not os.path.isfile(full):
        abort(404)
    return send_file(full)


@app.route("/return")
def safe_return():
    """Open-redirect-safe: only relative paths or allow-listed hosts."""
    target = request.args.get("next", "/")
    parsed = urlparse(target)
    if not parsed.netloc and not parsed.scheme:
        return redirect(target)  # relative path, stays on-site
    if parsed.hostname in ALLOWED_REDIRECT_HOSTS and parsed.scheme == "https":
        return redirect(target)
    return redirect("/")


@app.route("/settings", methods=["GET", "POST"])
def settings():
    """
    Update the logged-in user's bio -- ownership enforced from the session,
    parameterized write, and a CSRF token checked on POST.
    """
    user = current_user()
    if not user:
        return redirect("/login")

    if request.method == "POST":
        token = request.form.get("csrf_token", "")
        if not hmac.compare_digest(token, session.get("csrf_token", "")):
            abort(400, "bad csrf token")
        bio = request.form.get("bio", "")
        db = get_db()
        db.execute("UPDATE users SET bio = ? WHERE id = ?", (bio, user["id"]))
        db.commit()
        return redirect("/user/%s" % user["id"])

    session["csrf_token"] = secrets.token_urlsafe(32)
    return render_template("settings.html", user=user, csrf_token=session["csrf_token"])


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
