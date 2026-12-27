"""The Telegram bot: one message with the day's orders each evening, and an answer when a person writes to it.

It is off until you give it a token from Telegram's @BotFather. It asks for it, or reads TELEGRAM_BOT_TOKEN.
The token is a secret. It is never written to a file or shown in a message.
"""
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from getpass import getpass

import requests

from .config import ROOT
from .orders import NAMES, SETTINGS, daily_message, order_text, rupees, todays_orders
from .pipeline import load_json, save_json

LIMIT = 4000  # Telegram refuses messages above 4,096 characters
INDIA = timezone(timedelta(hours=5, minutes=30))
PEOPLE = ROOT / "data" / "live" / "telegram_people.json"  # stays on this computer and is not in git
SHORT = {"SBI": "SBIN", "STATE BANK": "SBIN", "HDFC": "HDFCBANK", "ICICI": "ICICIBANK", "HUL": "HINDUNILVR", "AIRTEL": "BHARTIARTL",
         "BHARTI": "BHARTIARTL", "L&T": "LT", "LARSEN": "LT", "INFOSYS": "INFY", "TATA CONSULTANCY": "TCS"}
HELP = ("I send simple orders for ten large Indian stocks every evening.\n\n"
        "today - all orders for the next market day\n"
        "SBI, Reliance, TCS... - the order for one stock\n"
        "capital 200000 - set your total capital\n"
        "bought SBI 8 1092 - tell me what you own: shares and price\n"
        "sold SBI 8 1100 - tell me what you sold: shares and price\n"
        "my stocks - what you own\n"
        "stop - no more daily messages\n\n"
        "A student project for practice. Not investment advice. You can lose money.")


def split_message(text):
    """Splits a long text at blank lines, so no order is cut in half."""
    parts, current = [], ""
    for block in text.split("\n\n"):
        if current and len(current) + len(block) + 2 > LIMIT:
            parts.append(current)
            current = ""
        current = f"{current}\n\n{block}" if current else block
    return parts + [current]


def find_stock(text):
    """The stock a person means: "sbi", "HDFC Bank" or "reliance". None if it is not one of the ten."""
    words = re.sub(r"\s+", " ", text.strip().upper())
    if words in NAMES:
        return words
    if words in SHORT:
        return SHORT[words]
    found = [code for code, name in NAMES.items() if len(words) >= 3 and words in name.upper()]
    return found[0] if len(found) == 1 else None


def reply_to(text, person):
    """The answer to one message. `person` keeps their money and shares, and is changed here."""
    words = text.strip().lstrip("/")
    lower = words.lower()
    holdings = {stock: tuple(value) for stock, value in person["holdings"].items()}
    booked = person.setdefault("booked", {})  # profit or loss of shares already sold, by month
    if lower in ("start", "help", "hi", "hello"):
        person["daily"] = True
        return HELP
    if lower == "stop":
        person["daily"] = False
        return "You will get no more daily messages. Write start to switch them on again."
    if lower == "today":
        return daily_message(person["money"], holdings, booked)
    if lower in ("my stocks", "mystocks", "portfolio"):
        own = [order_text(order) for order in todays_orders(person["money"], holdings, booked)["orders"] if order["held"]]
        return "\n\n".join(own) if own else "You have not told me about any shares yet. Write for example: bought SBI 8 1092"
    match = re.fullmatch(r"(?:capital|money)\s+(?:rs\.?\s*|₹\s*)?([\d,]+)", lower)
    if match:
        amount = int(match[1].replace(",", ""))
        if not 1_000 <= amount <= 1_000_000_000:
            return "Please choose an amount from ₹1,000 to ₹100,00,00,000."
        person["money"] = amount
        return f"Your total capital is now {rupees(amount)}. Write today to see your orders."
    match = re.fullmatch(r"bought\s+(.+?)\s+(\d{1,7})\s+(?:at\s+)?(\d+(?:\.\d+)?)", lower)
    if match:
        stock = find_stock(match[1])
        if not stock or not int(match[2]) or not float(match[3]):
            return "I did not understand that. Write for example: bought SBI 8 1092"
        person["holdings"][stock] = [int(match[2]), float(match[3]), str(datetime.now(INDIA).date())]
        return f"Noted: {int(match[2])} shares of {NAMES[stock]} at {rupees(float(match[3]), 2)}."
    if lower.startswith("sold "):
        match = re.fullmatch(r"sold\s+(.+?)\s+(\d{1,7})\s+(?:at\s+)?(\d+(?:\.\d+)?)", lower)
        if not match or not find_stock(match[1]):
            return "Tell me the shares and the price. Write for example: sold SBI 8 1100"
        stock, shares, price = find_stock(match[1]), int(match[2]), float(match[3])
        held, paid, *bought = person["holdings"].get(stock, [0, 0])
        if not 1 <= shares <= held:
            return f"You told me about {held} shares of {NAMES[stock]}, so I cannot take away {shares}."
        profit, month = shares * (price - paid), str(datetime.now(INDIA).date())[:7]
        booked[month] = round(booked.get(month, 0) + profit, 2)
        person["holdings"][stock] = [held - shares, paid, *bought]
        if held == shares:
            del person["holdings"][stock]
        return f"Noted: sold {shares} shares of {NAMES[stock]}. {'Profit' if profit >= 0 else 'Loss'}: {rupees(abs(profit))}. You still own {held - shares}."
    stock = find_stock(words)
    if stock:
        return order_text(next(order for order in todays_orders(person["money"], holdings, booked)["orders"] if order["stock"] == stock))
    return "I only know ten stocks: " + ", ".join(NAMES.values()) + ".\n\nWrite help to see what I can do."


class Bot:
    def __init__(self, token, post=requests.post):
        self.address, self.post = f"https://api.telegram.org/bot{token}/", post
        self.people, self.offset = load_json(PEOPLE) or {}, 0

    def call(self, method, **values):
        try:
            reply = self.post(self.address + method, json=values, timeout=40)
        except requests.RequestException as error:  # the full error would show the address, and so the token
            print(f"Telegram did not answer ({type(error).__name__}). I will try again.")
            return None
        if not reply.ok:
            print(f"Telegram refused {method} (code {reply.status_code}).")
            return None
        return reply.json()["result"]

    def send(self, chat, text):
        for part in split_message(text):
            self.call("sendMessage", chat_id=int(chat), text=part)

    def person(self, chat):
        return self.people.setdefault(str(chat), {"money": SETTINGS["money"], "holdings": {}, "daily": True, "last_day": None})

    def listen(self):
        """Waits up to 25 seconds for new messages and answers them. Only private chats, only text."""
        updates = self.call("getUpdates", offset=self.offset, timeout=25)
        if updates is None:
            time.sleep(5)
        for update in updates or []:
            self.offset = update["update_id"] + 1
            message = update.get("message") or {}
            if message.get("text") and message["chat"]["type"] == "private":
                chat = message["chat"]["id"]
                self.send(chat, reply_to(message["text"], self.person(chat)))
                save_json(self.people, PEOPLE)

    def send_daily(self, now):
        """One message for each person who wrote to the bot first and did not stop it."""
        today = str(now.date())
        for chat, person in self.people.items():
            if person["daily"] and person["last_day"] != today:
                self.send(chat, daily_message(person["money"], {s: tuple(v) for s, v in person["holdings"].items()}, person.get("booked")))
                person["last_day"] = today
        save_json(self.people, PEOPLE)


def run(refresh):
    """Runs until you stop it. `refresh` downloads the day's prices before the evening message."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token and sys.stdin.isatty():  # a person is at the keyboard; what they paste stays invisible
        token = getpass("Paste your bot token and press Enter (you will not see it): ").strip()
    if not token:
        print("The bot is off, because there is no token. Nothing is sent. This is today's message:\n\n" + daily_message())
        return
    bot, refreshed = Bot(token), None
    known = bot.call("getMe")
    if not known:
        print("Telegram did not accept this token. Copy it again from @BotFather and start the bot once more.")
        return
    print(f"The bot is running. Open https://t.me/{known['username']} and write: start  (Ctrl+C stops it)")
    while True:
        now = datetime.now(INDIA)
        if now.weekday() < 5 and f"{now:%H:%M}" >= SETTINGS["send_at"] and refreshed != now.date():
            try:
                refresh()
            except Exception as error:
                print(f"The new prices could not be downloaded ({type(error).__name__}). The last ones are used.")
            refreshed = now.date()
            bot.send_daily(now)
        bot.listen()
