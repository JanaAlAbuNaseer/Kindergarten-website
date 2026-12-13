# Kindergarten Website

A bilingual (Arabic / English), mobile-friendly website for a private kindergarten, built with **Flask** and **SQLite**.
Visitors browse the kindergarten, its programs and fees, and are sent to an enrollment form. Managers update the
content without touching code, and a developer panel controls the look, texts, links and accounts of the site.

> Language of the public site: Arabic (right-to-left) with an English switch.
> Language of the admin and developer panels: Arabic.

---

## Table of contents

1. [What the site does](#1-what-the-site-does)
2. [Who uses it (roles)](#2-who-uses-it-roles)
3. [Technology](#3-technology)
4. [Project structure](#4-project-structure)
5. [What you need to install](#5-what-you-need-to-install)
6. [First-time setup (Windows, step by step)](#6-first-time-setup-windows-step-by-step)
7. [Running the site and opening it](#7-running-the-site-and-opening-it)
8. [Everyday terminal commands](#8-everyday-terminal-commands)
9. [First configuration from the developer panel](#9-first-configuration-from-the-developer-panel)
10. [Configuration file (.env)](#10-configuration-file-env)
11. [Email, notifications and Google Sheets](#11-email-notifications-and-google-sheets)
12. [Enrollment: external form or built-in form](#12-enrollment-external-form-or-built-in-form)
13. [Database and backups](#13-database-and-backups)
14. [Security features](#14-security-features)
15. [Troubleshooting](#15-troubleshooting)
16. [What is still missing to become an official public website](#16-what-is-still-missing-to-become-an-official-public-website)

---

## 1. What the site does

**Public pages (no login needed)**

- **Home:** introduction, vision, quick information, a Google map, and a big "Register your child" button.
- **Programs:** the programs the kindergarten offers.
- **Fees:** levels with their fees, and active discounts (original price crossed out, price after discount, offer end date).
- **Comments:** visitors can leave a comment. It appears in a moving ticker only after the manager approves it.
- **Google review button** and **social media buttons** (Instagram, TikTok, Snapchat, WhatsApp, X, YouTube).
  A social button is shown only if a link is entered, and each button can use an uploaded icon image.
- **Language switch** (Arabic / English) and a responsive layout for phones, tablets and laptops.

**Enrollment**

- By default the big "Register your child" button opens the **external enrollment form** (for example a Google Form)
  whose link is set in the developer panel. No account is needed.
- If no external link is set, the site falls back to its **built-in registration**: parents create an account,
  log in, and submit a child application (see section 12).

**Manager (admin) panel**

- Manage programs, levels and fees, and discounts.
- Approve or hide visitor comments.
- Review built-in applications, change their status (pending / interview / approved / rejected) and schedule interviews.
- Receive reply notifications for the bug reports they send to the developer.
- Configure email notifications, the peak-time alert and the Google Sheet link.

**Developer panel**

- Edit **any text** on the site (Arabic and English).
- Change the **theme**: colors, font, font size and button roundness.
- Upload the **logo**, edit the kindergarten data (name, about, vision, address, map and review links),
  and set the social links and their icon images.
- Create manager accounts, reset their passwords, and edit account details (name, email, phone).
- Read the **error log** (every unexpected error is recorded with its details) and the **bug reports** sent by managers.

## 2. Who uses it (roles)

| Role | Needs an account? | Can do |
| --- | --- | --- |
| Visitor | No | Browse everything, leave a comment, open the enrollment form |
| Parent | Yes (built-in registration only) | Register a child, see the status of their applications |
| Admin (manager) | Yes, created by the developer | Manage programs, fees, comments, applications, notifications |
| Developer | Yes, created from the terminal | Everything the admin can see (read-only for most of it), plus texts, theme, site data, accounts, error log |

The developer account is created with `create_admin.py` (section 6). Manager accounts are created by the developer
from the developer panel (**Manager accounts**). A temporary password can force the manager to change it at first login.

## 3. Technology

- Python 3.13, Flask 3.1, Flask-SQLAlchemy 3.1, Flask-Login 0.6
- SQLite database (a single file, `rawda.db`, created automatically next to `app.py`)
- Jinja2 templates, plain CSS (one file, no framework), a little inline JavaScript for the mobile menu
- Optional: `gspread` for Google Sheets, `python-dotenv` to read the `.env` file
- Email through Gmail SMTP (SSL, port 465)

## 4. Project structure

```
rawda/
├── app.py                  # creates the app, registers all pages, error pages, starts the alert worker
├── config.py               # settings: secret key, database path, cookie security
├── models.py               # database tables (users, programs, levels, discounts, applications, comments, ...)
├── create_admin.py         # terminal helper to create the first developer (or admin) account
├── requirements.txt        # Python packages
├── .env.example            # template for the private .env file
├── .gitignore              # keeps secrets and local files out of Git
├── routes/                 # the pages (Flask blueprints)
│   ├── public.py           #   programs, fees, comments
│   ├── auth.py             #   login, logout, password reset, change password
│   ├── registration.py     #   built-in child registration (or redirect to the external form)
│   ├── admin*.py           #   manager pages: programs, fees, comments, applications, reports, notifications
│   └── developer*.py       #   developer pages: site data, texts, theme, staff accounts, error log
├── services/               # logic used by the pages
│   ├── i18n.py             #   all Arabic / English texts
│   ├── settings.py         #   site settings stored in the database + defaults
│   ├── theme.py            #   builds the colors / fonts CSS
│   ├── security.py         #   CSRF protection, security headers, login-attempt limits
│   ├── mailer.py           #   sends email (or prints it when email is not configured)
│   ├── notify.py           #   new-application email, peak-time alert, background jobs
│   ├── sheets.py           #   Google Sheets sync
│   └── pricing.py, passwords.py, errorlog.py, decorators.py
├── templates/              # HTML pages (Jinja2)
│   ├── base.html           #   the shared layout: top bar, navigation, footer
│   ├── admin/, developer/, errors/
│   └── home.html, programs.html, fees.html, login.html, ...
└── static/
    ├── css/style.css       # the whole design, responsive for phone / tablet / laptop
    └── uploads/            # logo and social icons uploaded from the developer panel (not in Git)
```

> Some files in `services/` and `routes/` (`integration_*.py`, `google_integration.py`, `microsoft_integration.py`,
> `scheduler.py`, `sync_service.py`, `notification_service.py`, `developer_integrations.py`) belong to an older,
> **unused** integration system. They are not loaded by `app.py` and can be removed (see section 16).

## 5. What you need to install

1. **Python 3.13** (python.org). During installation tick **"Add Python to PATH"**.
2. **Git** (git-scm.com), to save and upload the project to GitHub.
3. **VS Code** (code.visualstudio.com), the editor and terminal used in this guide.
4. The Python packages in `requirements.txt` (installed in step 6, inside a virtual environment).
5. Only if you use them: a Gmail account with an **app password** (email) and a Google Cloud **service account** (Google Sheets).

## 6. First-time setup (Windows, step by step)

Open VS Code, open the project folder, then open a terminal: **Terminal → New Terminal**.

```powershell
# 1. Go to the project folder
cd C:\Users\asus\rawda

# 2. Create a virtual environment (a private box for this project's packages). Do this once.
python -m venv venv

# 3. Activate it. The terminal line must start with (venv)
venv\Scripts\activate
```

If PowerShell refuses to run the activation script, run this once in that terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

```powershell
# 4. Install the packages
pip install -r requirements.txt

# 5. Create your private settings file from the template, then edit it in VS Code
copy .env.example .env

# 6. Create the first account (the developer)
python create_admin.py
```

`create_admin.py` asks for the role (type `developer`), first name, last name, email, phone (10 digits starting with `05`)
and password. The password must have at least 8 characters, 1 capital letter, 3 lowercase letters, 3 digits and 1 symbol.
Typing the password is hidden, this is normal.

The database file `rawda.db` is created automatically the first time the app runs.

## 7. Running the site and opening it

```powershell
venv\Scripts\activate        # only if the line does not start with (venv)
python app.py
```

When the terminal shows `Running on http://127.0.0.1:5000`, open a browser and go to:

```
http://127.0.0.1:5000
```

- Keep the terminal open while you use the site. Press **Ctrl + C** in it to stop the site.
- After changing a **Python file** (`.py`), stop the site and run it again. After changing a template or CSS file,
  just refresh the browser (**Ctrl + Shift + R**).
- Login page: `http://127.0.0.1:5000/login`. The developer panel is at `/developer/`.

**Open the site from your phone** (same Wi-Fi as the computer):

```powershell
ipconfig                       # find "IPv4 Address", for example 192.168.1.5
flask run --host=0.0.0.0       # run the site so other devices can reach it
```

Then open `http://192.168.1.5:5000` on the phone (use your own IPv4 address).

**Test the phone / tablet layout on the computer:** right-click the page → **Inspect**, then click the phone/tablet
icon (or press **Ctrl + Shift + M**) and choose a device.

## 8. Everyday terminal commands

| What you want | Command |
| --- | --- |
| Activate the virtual environment | `venv\Scripts\activate` |
| Run the site | `python app.py` |
| Stop the site | `Ctrl + C` |
| Install the packages | `pip install -r requirements.txt` |
| Install one package | `pip install gspread` |
| Create an account from the terminal | `python create_admin.py` |
| Check Python / Git versions | `python --version`, `git --version` |
| See which files changed | `git status` |
| Save a new version | `git add .` then `git commit -m "what changed"` |
| Upload to GitHub | `git push` |
| Download the latest version on another computer | `git pull` |
| Get the project on a new computer | `git clone <repository link>` |

Changed or new files are saved and uploaded with three commands:

```powershell
git add .
git commit -m "describe the change"
git push
```

## 9. First configuration from the developer panel

Log in as the developer and open the **Developer panel**. Do these once for each kindergarten:

1. **Kindergarten data and logo:** name (Arabic + English), about, vision, founding year, address, map embed link
   (only the `src` link from Google Maps → Share → Embed a map), directions link, Google review link, logo upload.
2. **Social links and icons:** paste each link (must start with `https://`). Leave one empty to hide its button.
   Optionally upload a small image (PNG / JPG / WEBP, up to 1 MB) to replace the letters on a button.
3. **Enrollment form link:** paste the external form link, or leave it empty to use the built-in registration.
4. **Theme:** main colors, background and text colors, font, font size, button roundness.
5. **Texts:** change any word on the site, in Arabic and in English.
6. **Manager accounts:** create the manager's account, copy the generated password (it is shown once) and hand it over.

Then log in as the manager and add the **programs**, **levels with fees** and any **discounts**.

## 10. Configuration file (.env)

Secrets and server settings live in a file named `.env` next to `app.py`. It is **never** uploaded to Git.
Copy `.env.example` to `.env` and fill it in.

| Setting | Meaning |
| --- | --- |
| `SECRET_KEY` | Long random text that signs login sessions. Required in production. |
| `APP_DEBUG` | `1` development (default), `0` production (friendly error pages, no technical details). |
| `COOKIE_SECURE` | `1` once the site runs on HTTPS. |
| `MAIL_USERNAME`, `MAIL_PASSWORD` | Gmail address and its **app password**. If empty, emails are printed in the terminal. |
| `NOTIFY_EMAIL` | Where application / alert emails are sent (comma-separated for several). Can also be set in the admin panel. |
| `SHEET_ID` | Google Sheet id or link. Can also be set in the admin panel. |
| `GOOGLE_CREDENTIALS` | Optional path to the service-account key. Default: `credentials.json` next to `app.py`. |

Generate a good secret key with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

## 11. Email, notifications and Google Sheets

Everything here is optional, and the site works without it. Open it from the manager panel: **Notifications & Google Sheet**.

**What it does (for the built-in registration)**

- Every new application sends an email to the kindergarten with the order number and the exact time.
- Every application is added as a row in a Google Sheet, and its row is updated when its status or interview time changes.
- A **peak-time alert** email is sent when pending applications reach a number you choose, at most once per interval you choose.
  A background thread checks every minute.

**Gmail**

1. In the kindergarten's Google account, turn on 2-Step Verification.
2. Create an **App password** (Google Account → Security → App passwords).
3. Put the address in `MAIL_USERNAME` and the app password in `MAIL_PASSWORD` in `.env`, then restart the site.
4. Use the **Send test email** button in the panel.

**Google Sheets**

1. In Google Cloud Console create a project and enable **Google Sheets API** and **Google Drive API**.
2. Create a **service account**, create a **JSON key** for it, rename the file to `credentials.json` and place it next to `app.py`.
3. Create a Google Sheet and **share it** (Editor) with the service account's email (the panel shows it).
4. Paste the sheet link in the panel, press **Test connection**, then **Upload all applications now**.

Never paste `credentials.json`, `.env` or the app password anywhere public, and never commit them.

> If the enrollment form is external (section 12), applications do not enter this site, so these emails and the sheet
> receive nothing. A Google Form already writes its answers to a Google Sheet and can email its owner.

## 12. Enrollment: external form or built-in form

- **External form (current default):** set the form link in the developer panel. The "Register your child" button opens it
  in a new tab and no account is needed. The old address `/register-child` also redirects there.
- **Built-in form:** leave the external link empty. Parents then register, log in, and submit an application with the child's
  name, birth date, gender, level and notes. The manager reviews it in **Applications**, schedules the interview and changes the status.
  The kindergarten also receives the notification email and the Google Sheet row (section 11).

## 13. Database and backups

- All data is in one file, `rawda.db`, next to `app.py`. It contains accounts, applications, comments, fees and every site setting.
- **Back it up regularly** by copying the file to a safe place while the site is stopped (or at a quiet time).
- New columns added by later versions are applied automatically at start-up without losing data (`add_missing_columns` in `app.py`).
- Uploaded images (logo, social icons) are stored in `static/uploads/`. Back this folder up too.
- Neither `rawda.db` nor `static/uploads/` is stored in Git, by design.

## 14. Security features

- Passwords are hashed (never stored as text) with a strength rule; temporary passwords force a change at the first login.
- Password reset by a 6-digit code sent to the email (10 minutes, 5 attempts, 60-second resend delay).
- Login attempt limits: 5 per email and 20 per IP address in 15 minutes.
- CSRF token on every form, security headers, hardened cookies (HttpOnly, SameSite, Secure on HTTPS).
- Uploads are limited in size (3 MB request, 1 MB per icon) and the image type is checked by its real content.
- Colors and fonts from the developer panel are validated before they are written into the page.
- Visitors never see technical error details. Errors are saved in the developer error log.
- A honeypot field protects the comment form against simple bots.

## 15. Troubleshooting

| Problem | Likely cause and fix |
| --- | --- |
| `ModuleNotFoundError: No module named 'services.notify'` | The file is missing or has a capital letter (`Notify.py`). Python is case-sensitive: rename it to `notify.py`. |
| `ModuleNotFoundError: No module named 'flask'` | The virtual environment is not active or packages are missing. Run `venv\Scripts\activate` then `pip install -r requirements.txt`. |
| The browser says "connection refused" | The site is not running. Run `python app.py` and keep the terminal open. |
| A white page with no content | Hard-refresh with Ctrl + Shift + R. Check the browser console and view the page source. |
| `BuildError ... could not build url for endpoint` | A template links to a page that is not registered in `app.py`. Check the endpoint name in the error. |
| `TemplateNotFound` | A template file is missing or in the wrong folder or has the wrong name. |
| Terminal does not accept typing | It is busy running the site. Press Ctrl + C, or open a second terminal with the **+** button. |
| `git` is not recognised | Install Git, then close and reopen VS Code. |
| Emails appear in the terminal instead of being sent | `MAIL_USERNAME` / `MAIL_PASSWORD` are not set in `.env` (or the site was not restarted). |
| The Google Sheet test fails | Check `credentials.json`, that the sheet is shared with the service-account email, and that both Google APIs are enabled. |
| Logo `404` in the console | No logo uploaded yet. Upload it from the developer panel. |

## 16. What is still missing to become an official public website

**Content and branding**

- Real logo in high quality, real brand colors, real texts (about, vision), real programs, levels and fees, real photos.
- Real social links, Google review link, map embed link, and the kindergarten's email address for notifications.
- Pages many official sites have: privacy policy, terms of use, contact page, FAQ. Because the site handles
  children's information, a clear privacy policy is important (review the Saudi Personal Data Protection Law requirements).
- A favicon, page titles and descriptions for search engines (SEO), and an Open Graph image for link previews.

**Hosting and operations**

- A **domain name** in the kindergarten's name and a **hosting** plan that runs Python (static hosts such as Netlify cannot run this app).
  Free tiers are fine for a trial. For the real launch use a paid plan that keeps files and the database safe.
- Run it with a production server (for example Waitress on Windows or Gunicorn on Linux), **not** `python app.py`.
- **HTTPS** certificate, `APP_DEBUG=0`, `COOKIE_SECURE=1`, a strong `SECRET_KEY` from `.env`.
- Add `ProxyFix` in `app.py` when the site sits behind a proxy, so real visitor IP addresses are used by the login limiter.
- With several server workers, the peak-alert thread runs once per worker. Move it to a scheduled task or run a single worker.
- **Automatic backups** of `rawda.db` and `static/uploads/`, and a tested restore.
- Uptime monitoring and an email alert when the site is down.
- The accounts of the kindergarten (domain, hosting, Gmail, Google Cloud) should belong to the kindergarten, with the developer as a delegate.

**Code quality**

- Automated tests (login, registration, fees calculation, permissions), because everything is tested by hand today.
- Real database migrations (for example Flask-Migrate) instead of the simple `add_missing_columns` helper,
  and a move from SQLite to PostgreSQL if traffic or the number of managers grows.
- Remove the unused legacy integration files, then pin the exact package versions in `requirements.txt` (`pip freeze`).
- Rate-limit storage that survives restarts and works across workers (the limiter uses the database today).
- Translate the admin and developer panels to English if non-Arabic readers will use them.
- Optional: show the live Google rating and review count on the home page (needs the Google Places API, which requires billing details).

**Before launch checklist**

1. Fill in all real data from the developer panel.
2. Test every page on a phone, a tablet and a laptop, in Arabic and in English.
3. Test the enrollment link, the comment approval flow and the manager login with the real accounts.
4. Set the production values in `.env`, deploy, enable HTTPS and test again on the real address.
5. Back up the database, then announce the website.