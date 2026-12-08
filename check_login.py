from pathlib import Path

from playwright.sync_api import (
    Error,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)


BASE_DIR = Path(__file__).resolve().parent
PROFILE_DIR = BASE_DIR / "browser-profile"


def main():
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1360, "height": 900},
        )

        try:
            page = context.pages[0] if context.pages else context.new_page()

            try:
                page.goto(
                    "https://www.threads.com/",
                    wait_until="domcontentloaded",
                    timeout=60_000,
                )
            except PlaywrightTimeoutError:
                print(
                    "Страница загружается дольше обычного. "
                    "Проверь открытое окно браузера."
                )

            print(
                "\nВ открывшемся браузере:\n"
                "1. Войди в свой Threads-аккаунт обычным способом.\n"
                "2. Открой ленту рекомендаций «Для вас» / For You.\n"
                "3. Проверь, отображаются ли посты.\n"
                "\nПока ничего не собираем и не отправляем."
            )

            input(
                "\nКогда проверишь ленту, вернись в терминал "
                "и нажми Enter для завершения: "
            )

        finally:
            context.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nПроверка остановлена.")
    except Error as error:
        print(f"\nОшибка браузера: {error}")