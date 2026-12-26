"""Точка входа: создаёт БД, загружает данные и запускает меню."""
from typing import Any, List, Tuple

from src import api
from src.database import create_database_and_tables, save_employers_and_vacancies
from src.db_manager import DBManager
from src.file_loader import load_vacancies_from_file


def format_salary(salary: Any) -> str:
    """Форматирует зарплату в человекочитаемую строку."""
    if salary is None:
        return "зарплата не указана"
    return f"{salary:,.2f}".replace(",", " ").replace(".00", "")


def print_vacancies(vacancies: List[Tuple[Any, ...]]) -> None:
    """Печатает список вакансий человекочитаемым текстом."""
    for company, name, salary, url in vacancies:
        print(f"- {company} | {name} | {format_salary(salary)} | {url}")


def user_interface(db: DBManager) -> None:
    """Меню взаимодействия с пользователем."""
    actions = {
        "1": "Список компаний и количество вакансий",
        "2": "Все вакансии",
        "3": "Средняя зарплата по вакансиям",
        "4": "Вакансии с зарплатой выше средней",
        "5": "Поиск вакансий по ключевому слову",
        "0": "Выход",
    }

    while True:
        print("\n=== Меню ===")
        for key, description in actions.items():
            print(f"{key} — {description}")
        choice = input("Выберите пункт меню: ").strip()

        if choice == "1":
            for name, count in db.get_companies_and_vacancies_count():
                print(f"- {name}: {count} вакансий")
        elif choice == "2":
            print_vacancies(db.get_all_vacancies())
        elif choice == "3":
            print(f"Средняя зарплата: {format_salary(db.get_avg_salary())}")
        elif choice == "4":
            print_vacancies(db.get_vacancies_with_higher_salary())
        elif choice == "5":
            keyword = input("Введите ключевое слово: ").strip()
            print_vacancies(db.get_vacancies_with_keyword(keyword))
        elif choice == "0":
            print("До встречи!")
            break
        else:
            print("Нет такого пункта. Попробуйте ещё раз.")


def main() -> None:
    """Запускает полный цикл работы приложения."""
    create_database_and_tables()

    print("\nПробую получить данные с hh.ru...")
    vacancies = api.fetch_all_vacancies()

    if not vacancies:
        print("API недоступен (403). Загружаю данные из файла hh_vacancies.json...")
        load_vacancies_from_file()
    else:
        employers = {v["employer"]["id"]: v["employer"] for v in vacancies}
        save_employers_and_vacancies(list(employers.values()), vacancies)

    db = DBManager()
    try:
        user_interface(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
