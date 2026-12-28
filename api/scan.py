#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vercel serverless entry — Firebase device scanner endpoint.
GET /api/scan  →  saare Firebase URLs scan karke online devices cache karta hai.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import asyncio
import logging
import time
from http.server import BaseHTTPRequestHandler

import bot as bot_module

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("vercel-scan")

_loop = None


def _get_loop():
    global _loop
    if _loop is None or _loop.is_closed():
        _loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_loop)
    return _loop


async def _run_scan():
    d = bot_module.load()
    fbs = d.get("firebases", [])
    if not fbs:
        return {"online": 0, "firebases": 0}

    devices = await bot_module.get_all_online_devices(d)
    bot_module.CACHED_DEVICES = devices

    for fb in fbs:
        fb_id = fb["id"]
        online = sum(1 for dv in devices if dv["fb_id"] == fb_id)
        bot_module.FB_DEVICE_COUNTS[fb_id] = {
            "label": fb.get("label", fb["url"][:30]),
            "online": online,
            "last_update": int(time.time()),
        }

    bot_module.LAST_SCAN_TIME = time.time()
    log.info(f"[SCAN] {len(devices)} online | {len(fbs)} fbs")
    return {"online": len(devices), "firebases": len(fbs)}


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            loop = _get_loop()
            result = loop.run_until_complete(_run_scan())
            self._send_json(200, {"ok": True, **result})
        except Exception as e:
            log.exception("scan error")
            self._send_json(500, {"error": str(e)})

    def do_POST(self):
        self.do_GET()
