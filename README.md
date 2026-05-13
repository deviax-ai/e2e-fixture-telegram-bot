# e2e-fixture-telegram-bot

Phase 2 fixture for the Deviax fixture-matrix.

A real `aiogram 3` Telegram bot in webhook mode, with the canonical fixture HTTP surface (`/healthz`, `/env`) on `$PORT`. Two inline-keyboard buttons (`Healthz`, `Env`) let an operator confirm post-deploy that every plane is alive: HTTP, webhook, and outbound Bot API.

**Do not use in prod.** No retries, no auth, no observability, hardcoded behaviors.

## How it works

```
Telegram ──HTTPS POST──► public URL ──► $PORT
                                          │
                                          ├── POST /webhook/{secret}  ─► aiogram dispatcher ─► /start, callbacks
                                          ├── GET  /healthz           ─► uptime probe
                                          └── GET  /env               ─► whitelisted env echo
```

On `/start` the bot replies with `Pick one:` and a 2-button inline keyboard:

- **Healthz** — bot calls its own `/healthz` over loopback and posts the response back to the chat.
- **Env** — same for `/env`.

The buttons hit the real HTTP endpoints, not in-memory copies. If both return `200 ok`, the deploy is healthy end-to-end.

## Env vars

| var | required | default | notes |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | yes | — | startup fails if missing |
| `TELEGRAM_WEBHOOK_BASE_URL` | yes | — | public HTTPS URL where this service is reachable |
| `TELEGRAM_WEBHOOK_SECRET` | no | random uuid4 each boot | path segment for the webhook URL |
| `PORT` | no | `8080` | server bind port |
| `APP_VERSION` | no | `dev` | echoed in `/env` |

Set a stable `TELEGRAM_WEBHOOK_SECRET` for deploys — otherwise the webhook URL rotates on every restart.

## Local run

```sh
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export TELEGRAM_BOT_TOKEN=...                       # from @BotFather
export TELEGRAM_WEBHOOK_BASE_URL=https://...        # ngrok / cloudflared / your domain
export TELEGRAM_WEBHOOK_SECRET=$(openssl rand -hex 16)

uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Then in Telegram send `/start` to the bot and click the buttons.

## Docker

```sh
docker build -t e2e-fixture-telegram-bot .
docker run --rm -p 8080:8080 \
    -e TELEGRAM_BOT_TOKEN=... \
    -e TELEGRAM_WEBHOOK_BASE_URL=https://... \
    -e TELEGRAM_WEBHOOK_SECRET=... \
    e2e-fixture-telegram-bot
```

## Deploy (Aura)

Aura assigns a public HTTPS URL at deploy time — pass it through `TELEGRAM_WEBHOOK_BASE_URL`. The bot calls `setWebhook` on startup and `deleteWebhook` on shutdown.
