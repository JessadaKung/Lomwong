"""Show recent Telegram chat IDs for the configured bot."""

from __future__ import annotations

import os
import sys

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:  # pragma: no cover - friendly runtime fallback.
    load_dotenv = None


def main() -> None:
    if load_dotenv is not None:
        load_dotenv()

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Missing TELEGRAM_BOT_TOKEN in .env", file=sys.stderr)
        raise SystemExit(1)

    try:
        import requests
    except ModuleNotFoundError as exc:
        print("Install dependencies first: pip install -r requirements.txt", file=sys.stderr)
        raise SystemExit(1) from exc

    response = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=20)
    if not response.ok:
        print(f"Telegram getUpdates failed: {response.status_code} {response.text}", file=sys.stderr)
        raise SystemExit(1)

    updates = response.json().get("result", [])
    if not updates:
        print("No updates yet. Send a message to your bot first, then run this again.")
        return

    seen: set[int] = set()
    for update in updates:
        message = update.get("message") or update.get("edited_message") or {}
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        if not chat_id or chat_id in seen:
            continue
        seen.add(chat_id)
        chat_type = chat.get("type", "unknown")
        title = chat.get("title") or " ".join(
            part for part in [chat.get("first_name"), chat.get("last_name")] if part
        )
        print(f"TELEGRAM_CHAT_ID={chat_id}  type={chat_type}  name={title or '-'}")


if __name__ == "__main__":
    main()
