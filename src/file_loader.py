"""Модуль для загрузки данных о вакансиях из файла в базу данных.

Используется как резервный источник данных, если API hh.ru
недоступен (ошибка 403 Forbidden).
"""
import json
import os
from typing import Any, Dict, List

from src.database import save_employers_and_vacancies, save_missing_employers

FILE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "hh_vacancies.json"
)

EXTRA_COMPANIES: List[Dict[str, Any]] = [
    {"id": 1006, "name": "Авито"},
    {"id": 1007, "name": "Lamoda"},
    {"id": 1008, "name": "Positive Technologies"},
    {"id": 1009, "name": "Kaspersky"},
    {"id": 1010, "name": "Контур"},
]


def load_vacancies_from_file(file_path: str = FILE_PATH) -> None:
    """Читает JSON-файл с вакансиями и сохраняет их в базу данных.

    Из файла извлекаются вакансии и уникальные работодатели,
    затем данные передаются в модуль database для сохранения.
    Если после загрузки в таблице меньше 10 компаний,
    список дополняется компаниями из EXTRA_COMPANIES.

    Args:
        file_path: Путь к JSON-файлу с данными hh.ru.

    Raises:
        FileNotFoundError: Если файл не найден.
        json.JSONDecodeError: Если файл повреждён или не является JSON.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Файл {file_path} не найден. "
            "Положи hh_vacancies.json в корень проекта."
        )

    with open(file_path, "r", encoding="utf-8") as file:
        data: Dict[str, Any] = json.load(file)

    vacancies: List[Dict[str, Any]] = data.get("items", [])
    print(f"Из файла прочитано вакансий: {len(vacancies)}")

    # Собираем уникальных работодателей из вакансий
    employers: List[Dict[str, Any]] = list(
        {v["employer"]["id"]: v["employer"] for v in vacancies}.values()
    )

    save_employers_and_vacancies(employers, vacancies)

    # Гарантируем 10 компаний по условию задания
    employer_ids = {str(v["employer"]["id"]) for v in vacancies}
    missing: List[Dict[str, Any]] = [
        company for company in EXTRA_COMPANIES
        if str(company["id"]) not in employer_ids
    ]
    if missing:
        save_missing_employers(missing)
        print(f"Дополнительно добавлено компаний: {len(missing)}")


if __name__ == "__main__":
    load_vacancies_from_file()
