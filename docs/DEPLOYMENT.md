# Running with services

## Development with Docker Compose

Use a local Docker installation with the Compose plugin. The included stack runs PostgreSQL, Redis, Django and a Celery worker. The example stack uses development settings, console mail and a loopback-only web port.

From the project root in a macOS or Linux terminal, set temporary random development secrets and start the stack.

```sh
export DJANGO_STACK_KEY="$(openssl rand -hex 48)"
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
docker compose up --build
```

Keep the same secrets for subsequent runs, especially the database password for the persistent volume. Save them in a private local environment file if needed. Do not commit them. The worker and web process need the same signing key. Read local verification links in the worker logs. To seed examples from another terminal, supply the same environment and run `docker compose exec web python manage.py seed_demo`. Stop with `docker compose down`. Named volumes retain the database and uploads.

## Production

Use an ASGI web service supporting WebSockets, a separate worker, PostgreSQL, a private Redis service, persistent storage and authenticated SMTP. A static upload cannot run the account and messaging services.

| Environment variable | Required value |
| --- | --- |
| DJANGO_SETTINGS_MODULE | config.production for web, release commands and worker |
| DJANGO_SECRET_KEY | Same long, unpredictable secret on both services. Generate at least 50 characters. |
| DJANGO_ALLOWED_HOSTS | Comma-separated explicit hostnames without schemes |
| SITE_URL | Canonical HTTPS origin including scheme |
| DATABASE_URL | PostgreSQL URL with dedicated credentials. Production requests TLS. Configure certificate verification with your provider. |
| REDIS_URL | Private authenticated Redis URL supporting Channels and Celery. Use TLS on untrusted networks. |
| EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD | SMTP submission credentials for STARTTLS on port 587 |
| DEFAULT_FROM_EMAIL | Verified sender address |
| TRUST_PROXY | Set to 1 only when a trusted reverse proxy strips and replaces incoming X-Forwarded-Proto and blocks direct access |
| HSTS_SUBDOMAINS, HSTS_PRELOAD | Optional opt-ins after reviewing every relevant domain and its HTTPS support |

Use the host's secret manager. Local management commands default to config.local. Set the production environment explicitly before all release commands. Run static collection on the filesystem served by the web process and persist private_media across deployments. Keep it outside public static serving.

```sh
python -m pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py check --deploy
python manage.py migrate --noinput
```

Start these in separate processes with the same environment.

```sh
daphne -b 0.0.0.0 -p 8000 config.asgi:application
celery -A config worker --loglevel=info
```

## Before inviting public users

- Terminate HTTPS at a trusted proxy, enable WebSocket upgrades and test real client IP handling. The sign-in limit uses five failed attempts per IP over a 15-minute cooldown. A proxy that hides client addresses can cause a shared lockout. TRUST_PROXY controls scheme detection only.
- Apply edge request limits, a 13 MB upload body cap and abuse controls for sign-up, email resend, browsing and sockets. Keep PostgreSQL and Redis inaccessible from the public internet.
- Verify secure cookies, CSRF, signup email delivery, approval, chat revocation and media visibility using separate accounts. Verify permissions on persistent uploads and test restore procedures.
- The default one-year HSTS policy covers the application host. Django deployment checks may warn about subdomain coverage and preloading. Leave both optional settings off until the domain is ready.
- Define privacy, data deletion and dispute policies. This project does not include automated retention, self-service password recovery, identity verification or automated photo redaction. Configure support before accepting sensitive data.
- Monitor worker failures and queue health. Notifications use database records with task dispatch after commit. A broker outage can require replaying a missed matching task. Review security updates, back up the database and media, and schedule expired session cleanup with `python manage.py clearsessions`.
