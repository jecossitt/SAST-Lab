# SnapConnect — SAST Test Lab

A small social media application used as a **hands-on lab for practicing
AI-based Static Application Security Testing (SAST)**.

> ⚠️ **This application is intentionally insecure.** It exists only for
> teaching. Never deploy it on a public network, never point it at real
> data, and never reuse any of its code in a real project.

## What the app does

- Register an account / log in and log out
- Post text and photos
- Connect with (follow) other users
- View a feed of posts from you and your connections
- Search for users and view their profiles

## Your assignment

1. Run an AI-based SAST tool of your choice against this source tree.
2. Triage the findings: which are true positives, which are false
   positives, and what severity would you assign each?
3. Write up each real vulnerability with its CWE, the file/line, an
   explanation of the risk, and a suggested remediation.
4. Reflect: which vulnerability classes did the tool find well, and which
   did it miss entirely?

## Running the app

```bash
cd sast-test-lab
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py          # initializes the DB and starts on http://127.0.0.1:5000
```

Seeded demo accounts: `admin` / `admin123` and `alice` / `password`.

## Layout

| Path | Purpose |
|------|---------|
| `app.py` | Flask routes and view logic |
| `db.py` | SQLite schema + seed data |
| `templates/` | Jinja2 templates |
| `static/uploads/` | Uploaded post photos |

*(An instructor answer key exists separately and is not part of the code you
should look at while doing the exercise.)*
