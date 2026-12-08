from filters import looks_like_vacancy


TESTS = [
    (
        "Ищем вайбкодера-разработчика. Нужно исправлять баги "
        "и поддерживать действующий софт.",
        True,
    ),
    (
        "Шукаю людину з навичками програмування для роботи "
        "над власним технологічним проєктом.",
        True,
    ),
    (
        "Шукаємо (віддалено) AI Automation Specialist до нас в агенцію.",
        True,
    ),
    (
        "Шукаю крутого TA Operations & Automation Lead. "
        "Потрібна людина з рекрутингу, яка автоматизує процеси.",
        True,
    ),
    (
        "Я - рекрутер в IT. Junior Frontend Developer ЗНАЙДІТЬСЯ!",
        True,
    ),
    (
        "Шукаю AI Engineer. Хочу познайомитися з людиною, "
        "яка вміє створювати AI-продукти.",
        True,
    ),
    (
        "Я Python-разработчик, ищу удалённую работу.",
        False,
    ),
    (
        "Шукаю роботу Python developer. Працюю з API.",
        False,
    ),
    (
        "IT-компании, возьмите меня на стажировку!",
        False,
    ),
    (
        "Хто пише код через локальні ШІ? Яке залізо купували?",
        False,
    ),
    (
        "Начинаю строить компанию по внедрению искусственного "
        "интеллекта в бизнес. Уже разработал ИИ-ассистента.",
        False,
    ),
    (
        "Предлагаю услуги: создаю ботов и автоматизацию на Python.",
        False,
    ),
    (
        "Шукаю невеликі проєкти у сфері AI Automation. "
        "Можу допомогти з: налаштуванням сценаріїв у n8n. "
        "Відкрита до невеликих завдань і співпраці з бізнесом.",
        False,
    ),
    (
        "Я тех. руководитель из IT. "
        "И теперь я не могу найти работу. "
        "Если среди вас есть те, кому требуется опытный "
        "специалист - дайте знать.",
        False,
    ),
    (
        "Є тут ті, кому потрібен розробник? "
        "Пишу код, автоматизації, ботів та вебсервіси.",
        False,
    ),
    (
        "We're Looking for an App Developer. "
        "Interested? DM your portfolio or GitHub profile.",
        True,
    ),
    (
        "Вакансия в мобильном GTA RP-проекте. "
        "От 3 лет коммерческой разработки на Pawn. Разработка серверной логики.",
        True,
    ),
    (
        "Подумав, що проблема тотальних відмов на HH — мій вибір "
        "вакансій. Решил включить автоотклики. ИИ платформы должен "
        "разбираться. Вашему вниманию 2 вакансии, на которые "
        "откликнулся HH. По образованию я востоковед.",
        False,
    ),
    (
        "Вакансия: Python Backend Developer. Удалённо. "
        "Присылайте резюме в личные сообщения.",
        True,
    ),
    (
        "I'm currently looking for new opportunities. "
        "I have 6+ years of experience in Python, Django, FastAPI. "
        "Open to Senior Full-Stack roles. "
        "If you're hiring or know of an opportunity, feel free to DM me. "
        "#OpenToWork #Hiring #AI",
        False,
    ),
    (
        "ART ELECTRO в поиске преподавателя! Вакансия: Преподаватель "
        "технических дисциплин. Ищем технического специалиста. "
        "Современные технологии автоматизации.",
        False,
    ),
]


def main():
    errors = 0

    for text, expected in TESTS:
        actual = looks_like_vacancy(text)
        passed = actual == expected

        if not passed:
            errors += 1

        status = "OK" if passed else "ОШИБКА"
        print(f"{status}: ожидалось {expected}, получено {actual}")
        print(text)
        print()

    print(f"Всего проверок: {len(TESTS)}. Ошибок: {errors}")

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()