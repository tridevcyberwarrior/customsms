#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vercel serverless entry — aiogram webhook handler."""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json, asyncio, logging
from http.server import BaseHTTPRequestHandler
from aiogram.types import Update
import bot as bot_module

logging.basicConfig(level=logging.INFO)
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
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/webhook"):
            self._send_json(200, {"status": "ok", "bot": "alive"})
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length) if length else b"{}"
            update_data = json.loads(body.decode("utf-8"))
            loop = _get_loop()
            loop.run_until_complete(_process_update(update_data))
            self._send_json(200, {"ok": True})
        except Exception as e:
            log.exception("webhook error")
            self._send_json(500, {"error": str(e)})
