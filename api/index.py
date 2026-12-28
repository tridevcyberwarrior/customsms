#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vercel serverless entry — aiogram webhook handler.
Koi bhi GET path par health check 200 deta hai,
POST par Telegram update process karta hai.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import asyncio
import logging
from http.server import BaseHTTPRequestHandler

from aiogram.types import Update

import bot as bot_module

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("vercel-entry")

_loop = None


def _get_loop():
    global _loop
    if _loop is None or _loop.is_closed():
        _loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_loop)
    return _loop


async def _process_update(update_data: dict):
    bot, dp = await bot_module.setup_bot()
    update = Update.model_validate(update_data, context={"bot": bot})
    await dp.feed_update(bot, update)


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # Health check — koi bhi path ho, 200 do
        self._send_json(200, {"status": "ok", "bot": "alive"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b"{}"
            update_data = json.loads(raw.decode("utf-8"))

            loop = _get_loop()
            loop.run_until_complete(_process_update(update_data))

            self._send_json(200, {"ok": True})
        except Exception as e:
            log.exception("webhook error")
            self._send_json(500, {"error": str(e)})
