import argparse
import logging
import os
import random
import re
import sqlite3
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv
from playwright.sync_api import (
    Error as PlaywrightError,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

from filters import looks_like_vacancy, matches_my_stack
from read_feed import EXTRACT_POSTS


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

PROFILE_DIR = BASE_DIR / "browser-profile"
DB_PATH = BASE_DIR / "sent.db"

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
INTERVAL_MIN = max(15, int(os.getenv("CHECK_INTERVAL_MINUTES", "60")))
SCROLLS = max(2, int(os.getenv("SCROLLS", "8")))
HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger("watcher")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS sent ("
        "post_id TEXT PRIMARY KEY, "
        "sent_at TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS meta ("
        "key TEXT PRIMARY KEY, value TEXT)"
    )
    conn.commit()
    return conn


def send_telegram(client, text):
    # Ошибки без URL, потому что токен находится в адресе запроса.
    try:
        response = client.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            json={
                "chat_id": CHAT_ID,
                "text": text[:4000],
                "link_preview_options": {"is_disabled": True},
            },
        )
    except httpx.RequestError:
        raise RuntimeError("Не удалось подключиться к Telegram") from None

    if response.status_code != 200:
        raise RuntimeError(f"Telegram вернул HTTP {response.status_code}")


def clean_text(text):
    lines = []

    for line in text.splitlines():
        line = line.strip()

        if not line or line == "Перевести":
            continue

        if re.fullmatch(r"[\d\s/.,KkКк]+", line):
            continue

        lines.append(line)

    return "\n".join(lines)


def warn_once(conn, client, message):
    row = conn.execute(
        "SELECT value FROM meta WHERE key = 'last_warning'"
    ).fetchone()

    now = time.time()

    if row and now - float(row[0]) < 12 * 3600:
        return

    send_telegram(client, f"⚠️ {message}")

    conn.execute(
        "INSERT OR REPLACE INTO meta (key, value) "
        "VALUES ('last_warning', ?)",
        (str(now),),
    )
    conn.commit()


def collect_posts():
    collected = {}

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=HEADLESS,
            viewport={"width": 1360, "height": 900},
        )

        try:
            page = (
                context.pages[0]
                if context.pages
                else context.new_page()
            )

            page.goto(
                "https://www.threads.com/",
                wait_until="domcontentloaded",
                timeout=60_000,
            )

            try:
                page.wait_for_selector(
                    'a[href*="/post/"]',
                    state="attached",
                    timeout=30_000,
                )
            except PlaywrightTimeoutError:
                pass

            page.wait_for_timeout(5000)

            if "login" in page.url:
                return {}, True

            for step in range(SCROLLS):
                for post in page.evaluate(EXTRACT_POSTS):
                    old = collected.get(post["id"])

                    if old is None or len(post["text"]) > len(old["text"]):
                        collected[post["id"]] = post

                if step < SCROLLS - 1:
                    page.mouse.move(680, 650)
                    page.mouse.wheel(0, 750)
                    page.wait_for_timeout(3500)

        finally:
            context.close()

    return collected, False


def run_cycle(conn, client):
    posts, login_problem = collect_posts()

    if login_problem:
        warn_once(
            conn,
            client,
            "Threads просит войти заново. Запусти check_login.py "
            "и войди в аккаунт.",
        )
        log.warning("Нужен повторный вход")
        return

    if not posts:
        warn_once(
            conn,
            client,
            "Не удалось прочитать ленту Threads: посты не найдены.",
        )
        log.warning("Посты не найдены")
        return

    sent_count = 0

    for post in posts.values():
        text = post["text"]

        if not text or not looks_like_vacancy(text):
            continue

        exists = conn.execute(
            "SELECT 1 FROM sent WHERE post_id = ?",
            (post["id"],),
        ).fetchone()

        if exists:
            continue

        label = (
            "⭐ Подходит по стеку"
            if matches_my_stack(text)
            else "Вакансия"
        )

        message = f"{label}\n\n{clean_text(text)[:3000]}\n\n{post['url']}"

        send_telegram(client, message)

        conn.execute(
            "INSERT OR IGNORE INTO sent (post_id) VALUES (?)",
            (post["id"],),
        )
        conn.commit()

        sent_count += 1
        time.sleep(1.2)

    log.info(
        "Прочитано постов: %s. Отправлено новых вакансий: %s",
        len(posts),
        sent_count,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    if not TOKEN or not CHAT_ID:
        raise SystemExit("Заполни TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID в .env")

    conn = init_db()

    with httpx.Client(timeout=30) as client:
        while True:
            try:
                run_cycle(conn, client)
            except (PlaywrightError, RuntimeError) as error:
                log.error("Ошибка цикла: %s", error)

            if args.once:
                break

            delay = INTERVAL_MIN * 60 + random.randint(0, 600)
            log.info("Следующая проверка через %s мин.", delay // 60)
            time.sleep(delay)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Остановлено")