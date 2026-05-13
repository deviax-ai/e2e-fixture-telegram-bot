import logging

import httpx
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

log = logging.getLogger(__name__)

KEYBOARD = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="Healthz", callback_data="hz"),
            InlineKeyboardButton(text="Env", callback_data="env"),
        ]
    ]
)


def build_dispatcher(loopback_base: str) -> Dispatcher:
    """Build dispatcher with handlers bound to a loopback HTTP base URL."""
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def on_start(message: Message) -> None:
        await message.answer("Pick one:", reply_markup=KEYBOARD)

    @dp.callback_query(F.data.in_({"hz", "env"}))
    async def on_pick(cb: CallbackQuery) -> None:
        path = "/healthz" if cb.data == "hz" else "/env"
        url = loopback_base.rstrip("/") + path
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(url)
                body = r.text
                status = r.status_code
        except httpx.HTTPError as exc:
            await cb.answer("error", show_alert=False)
            if cb.message is not None:
                await cb.message.answer(f"{path} → request failed: {exc!s}")
            return

        await cb.answer("ok" if status == 200 else f"http {status}")
        if cb.message is not None:
            await cb.message.answer(f"`{path}` → {status}\n```\n{body}\n```", parse_mode="Markdown")

    return dp


def build_bot(token: str) -> Bot:
    return Bot(token=token)
