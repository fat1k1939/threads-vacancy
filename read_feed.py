import json
from pathlib import Path

from playwright.sync_api import (
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

from filters import looks_like_vacancy


BASE_DIR = Path(__file__).resolve().parent
PROFILE_DIR = BASE_DIR / "browser-profile"

RESULT_FILE = BASE_DIR / "feed_sample.json"
VACANCIES_FILE = BASE_DIR / "vacancies_sample.json"


EXTRACT_POSTS = r"""
() => {
    const results = new Map();

    function postKey(href) {
        try {
            const url = new URL(href, location.origin);

            if (!/(^|\.)threads\.(com|net)$/.test(url.hostname)) {
                return null;
            }

            const match = url.pathname.match(
                /^\/@[^/]+\/post\/([^/]+)\/?$/
            );

            if (!match) {
                return null;
            }

            return {
                id: match[1],
                url: url.origin + url.pathname.replace(/\/$/, "")
            };
        } catch {
            return null;
        }
    }

    for (const link of document.querySelectorAll("a[href]")) {
        const post = postKey(link.href);

        if (!post || results.has(post.id)) {
            continue;
        }

        let node = link;
        let candidate = "";

        for (let depth = 0; node && depth < 14; depth++) {
            if (node === document.body) {
                break;
            }

            const ids = new Set();

            for (const nestedLink of node.querySelectorAll("a[href]")) {
                const nestedPost = postKey(nestedLink.href);

                if (nestedPost) {
                    ids.add(nestedPost.id);
                }
            }

            // Не захватываем контейнер нескольких публикаций.
            if (ids.size > 1) {
                break;
            }

            const text = (node.innerText || "").trim();

            if (
                ids.has(post.id) &&
                text.length >= 30 &&
                text.length <= 8000
            ) {
                candidate = text;
            }

            node = node.parentElement;
        }

        results.set(post.id, {
            id: post.id,
            url: post.url,
            text: candidate
        });
    }

    return [...results.values()];
}
"""


def main():
    collected = {}

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1360, "height": 900},
        )

        try:
            page = (
                context.pages[0]
                if context.pages
                else context.new_page()
            )

            print("Открываю Threads...")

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
                print(
                    "Ссылки на посты пока не появились. "
                    "Проверь, что открылась лента и вход сохранён."
                )

            page.wait_for_timeout(5000)

            # Считываем карточки и делаем три прокрутки.
            for step in range(4):
                posts = page.evaluate(EXTRACT_POSTS)

                for post in posts:
                    old = collected.get(post["id"])

                    if (
                        old is None
                        or len(post["text"]) > len(old["text"])
                    ):
                        collected[post["id"]] = post

                print(
                    f"Проход {step + 1}/4: "
                    f"всего уникальных ссылок — {len(collected)}"
                )

                if step < 3:
                    page.mouse.move(680, 650)
                    page.mouse.wheel(0, 750)
                    page.wait_for_timeout(4000)

            # Сохраняем все прочитанные карточки.
            RESULT_FILE.write_text(
                json.dumps(
                    list(collected.values()),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            # Отбираем предполагаемые вакансии.
            vacancies = [
                post
                for post in collected.values()
                if looks_like_vacancy(post["text"])
            ]

            VACANCIES_FILE.write_text(
                json.dumps(
                    vacancies,
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            print(f"\nНайдено публикаций: {len(collected)}")
            print(
                "Похожи на предложения работы: "
                f"{len(vacancies)}"
            )

            for number, post in enumerate(vacancies, start=1):
                print(f"\n--- ОБЪЯВЛЕНИЕ {number} ---")
                print(post["url"])
                print(post["text"][:2000])

            if not vacancies:
                print(
                    "\nВ этой порции ленты подходящих "
                    "объявлений не найдено."
                )

            print(
                "\nВсе прочитанные посты: feed_sample.json"
                "\nПрошедшие фильтр: vacancies_sample.json"
            )

        finally:
            context.close()


if __name__ == "__main__":
    main()