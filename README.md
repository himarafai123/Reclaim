# Reclaim
[Live Interactive Demo](https://reclaim-seven-bay.vercel.app/)

A community lost and found for Sri Lanka built with Django, PostgreSQL and browser-based real-time messaging.

![Illustration of a train crossing a hill-country bridge](static/scene.svg)

A lost backpack can appear in several social media groups under different names. A public photo helps someone recognise it, but publishing every detail makes a false claim easier. Reclaim puts the listings in one searchable board and lets the person who posted an item verify a response before revealing a meeting point.

## See it working

### Local setup on macOS or Linux

Install Python 3.12 and open the extracted Reclaim directory containing manage.py.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Open [the board](http://127.0.0.1:8000/). The seed command is optional and adds 12 labelled read-only examples. Skip it for an empty database. You can rerun it without duplicating items. Local mode uses SQLite, an in-process channel layer and synchronous Celery tasks. No API keys, Node build or running Redis instance are needed.

### Returning to Reclaim

Verify your email once, then use your email address or username and password. A unique username can be typed with different capitalisation. If two existing usernames differ only in case, use the exact spelling or your email. Select **Keep me signed in for 30 days** on a personal device. Without this option, the session lasts 24 hours. Staff sessions retain the shorter limit. Signing out ends the session. Use the same browser profile and website address when returning.

If you did not receive your email, open **Resend verification email** on the sign-in page. For a verified account, **Forgot your password?** sends your username and a reset link valid for one hour. Use a consistent SITE_URL, a persistent database and a stable secret key when deploying.

**Local email appears in the server terminal.** Select Sign in, then Create an account. Copy the complete verification URL from the terminal into your browser, select Verify email, then sign in. Links expire after 24 hours. To request another, use Resend verification email on the sign-in page. The example accounts cannot log in.

Stop with Ctrl+C. To restart, activate the environment and run the last command again. The SQLite database and uploads persist locally.

## Try the complete workflow

1. In a normal browser window, create a verified account. Report a **Lost** blue canvas backpack in Kandy today. Choose Bags and keep an identifying feature private.
2. Open a private window for a second account. Post a **Found** blue backpack in the same category, town and date. Ask which initials are written on the inner tag. Use a staffed public desk as the handover point.
3. Check the first account's Inbox. Open the matching found report and submit the initials. The account that posted the report can review the answer in My reports.
4. Approve it from the second account. Both accounts can now open the private handover thread. Send a message with both windows open. Mark the item returned once the handover has actually happened. Close the separate lost listing from its owner's account.
5. To try moderation, run `python manage.py createsuperuser`, sign in as that staff user and open [Review](http://127.0.0.1:8000/staff/). Use an ordinary account to flag a real test listing. Review the flag, hide or restore the listing and inspect activity.

Use fictional data while testing. Photos, descriptions, town and item dates on open listings are public. A verified email confirms access to an inbox. Ownership still requires human judgment.

## Features

- Search by keyword, location, colour or category. Filter and sort recent reports. Explore the current page on a locally bundled map with town-level markers.
- Attach up to three photos. Images are decoded, resized and re-encoded with fresh filenames.
- Receive matching suggestions and notifications. Review the claimant's answer privately and approve one response at a time.
- Message an approved participant. Cancel an approval to reopen the listing, or confirm a return and retain read-only chat history.
- Review suspicious listings through a staff queue with report totals and activity records.

## Stack and structure

| Path | Responsibilities |
| --- | --- |
| config/ | Django settings, routing, ASGI entry point, Celery and security headers |
| accounts/ | Custom user, signed verification links, notifications and write limits |
| reports/ | Search, uploads, matching, privacy-aware photo delivery, moderation and public REST endpoints |
| claims/ | Claim lifecycle, transactions, messaging and Channels connections |
| templates/ | Server-rendered Django templates and reusable components |
| static/ | Responsive CSS, JavaScript, local fonts, SVG illustration, demo images and Leaflet |
| docs/ | Architecture, data handling, deployment and asset sources |
| .github/workflows/ | Migration checks and automated tests |

Django 5.2 handles forms, sessions, CSRF and persistence. Django REST Framework exposes public report data. Leaflet displays a bundled map of Sri Lanka derived from OpenStreetMap. The map includes major roads and town labels, with more street detail around supported towns. Channels delivers chat updates. Redis and Celery support shared messaging and asynchronous matching in the service-based setup.

## Tests and code checks

Run in a local virtual environment, with the local settings module.

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

The tests cover email activation, login throttling, hidden reports, API privacy, image metadata, matching, duplicate claims, owner checks, chat access, closure and moderation. Optional formatting checks use `python -m pip install ruff`, `ruff check .` and `ruff format --check .`.

## Further reading

- [Architecture, API and matching](docs/ARCHITECTURE.md)
- [Docker setup and production checklist](docs/DEPLOYMENT.md)
- [Assets and credits](docs/ASSETS.md)

### Vercel design previews

When VERCEL_ENV is preview, the WSGI and ASGI entry points isolate the preview from the production configuration. The design preview uses the repository's 12 fictional examples, serves local assets and allows only read-only pages. Sign-in, registration and recovery forms are disabled. The Vercel deployment and branch hostnames must be available through VERCEL_URL and VERCEL_BRANCH_URL. Test account operations separately in a configured staging environment.
