"""Sends the cards to Telegram. Off by default, and secrets come only from environment variables.

FIVEFOLD_TELEGRAM   not set = off, "dry-run" = show what would be sent, "send" = really send
TELEGRAM_BOT_TOKEN  the bot's secret token
TELEGRAM_CHAT_ID    who receives the message
"""
import os

import requests

LIMIT = 4000  # Telegram refuses messages above 4,096 characters


def split_message(text):
    """Splits a long text at blank lines, so no card is cut in half."""
    parts, current = [], ""
    for block in text.split("\n\n"):
        if current and len(current) + len(block) + 2 > LIMIT:
            parts.append(current)
            current = ""
        current = f"{current}\n\n{block}" if current else block
    return parts + [current]


def offer_to_send(text):
    mode = os.environ.get("FIVEFOLD_TELEGRAM", "off")
    if mode == "off":
        return "off"
    parts = split_message(text)
    if mode != "send":
        print(f"\n[Telegram dry run: {len(parts)} message(s) would be sent. Nothing was sent.]")
        return "dry-run"
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
    for part in parts:
        reply = requests.post(url, json={"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": part}, timeout=30)
        if not reply.ok:  # do not raise the usual error: its text would show the token
            raise SystemExit(f"Telegram refused the message (code {reply.status_code}).")
    return "sent"
