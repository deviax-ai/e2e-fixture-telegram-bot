import logging
import time
from contextlib import asynccontextmanager

from aiogram.types import Update
from fastapi import FastAPI, Request, Response

from app import bot as bot_module
from app import settings as settings_module

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("e2e-fixture-telegram-bot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = settings_module.load()
    bot = bot_module.build_bot(cfg.bot_token)
    loopback = f"http://127.0.0.1:{cfg.port}"
    dp = bot_module.build_dispatcher(loopback_base=loopback)

    app.state.settings = cfg
    app.state.bot = bot
    app.state.dispatcher = dp
    app.state.started_at = time.monotonic()

    app.add_api_route(cfg.webhook_path, _make_webhook_handler(bot, dp), methods=["POST"])

    await bot.set_webhook(cfg.webhook_url, drop_pending_updates=True)
    log.info("webhook set: %s", cfg.webhook_url)

    try:
        yield
    finally:
        try:
            await bot.delete_webhook()
        except Exception as exc:
            log.warning("delete_webhook failed: %s", exc)
        await bot.session.close()


def _make_webhook_handler(bot, dp):
    async def handler(request: Request) -> Response:
        data = await request.json()
        update = Update.model_validate(data, context={"bot": bot})
        await dp.feed_webhook_update(bot, update)
        return Response(status_code=200)

    return handler


app = FastAPI(lifespan=lifespan, title="e2e-fixture-telegram-bot")


@app.get("/healthz")
async def healthz(request: Request) -> dict:
    started_at = getattr(request.app.state, "started_at", None)
    uptime_s = int(time.monotonic() - started_at) if started_at is not None else 0
    return {"status": "ok", "uptime_s": uptime_s}


@app.get("/env")
async def env(request: Request) -> dict:
    cfg = request.app.state.settings
    return settings_module.public_env_echo(cfg)
