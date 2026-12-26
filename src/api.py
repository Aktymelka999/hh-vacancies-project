"""Модуль для взаимодействия с API hh.ru."""
import time
from typing import Any, Dict, List, Optional

import requests

HH_API_URL = "https://api.hh.ru"

COMPANY_NAMES: List[str] = [
    "Яндекс",
    "VK",
    "Т-Банк",
    "Сбер",
    "Авито",
    "Ozon",
    "Lamoda",
    "Positive Technologies",
    "Kaspersky",
    "Контур",
]


HEADERS = {
    "User-Agent": "hh-coursework-app/1.0 (gertrudadeputat35@gmail.com)"
}


def get_employer_info(company_name: str) -> Optional[Dict[str, Any]]:
    """Ищет работодателя по названию и возвращает его данные.

    Args:
        company_name: Название компании для поиска.

    Returns:
        Словарь с данными работодателя или None, если не найден.
    """
    try:
        response = requests.get(
            f"{HH_API_URL}/employers",
            headers=HEADERS,
            params={"text": company_name, "per_page": 1},
            timeout=10,
        )
        response.raise_for_status()
        items = response.json().get("items", [])
        return items[0] if items else None
    except requests.exceptions.RequestException as error:
        print(f"Ошибка поиска компании '{company_name}': {error}")
        try:
            print(f"  Ответ сервера: {response.text[:300]}")
        except Exception:
            pass
        return None


def fetch_vacancies_for_employer(
    employer_id: int, per_page: int = 100
) -> List[Dict[str, Any]]:
    """Получает вакансии работодателя со всеми страницами выдачи.

    Args:
        employer_id: Идентификатор работодателя на hh.ru.
        per_page: Количество вакансий на одной странице (максимум 100).

    Returns:
        Список словарей с вакансиями.
    """
    all_items: List[Dict[str, Any]] = []
    page = 0

    while True:
        try:
            response = requests.get(
                f"{HH_API_URL}/vacancies",
                headers=HEADERS,
                params={
                    "employer_id": employer_id,
                    "per_page": per_page,
                    "page": page,
                },
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.RequestException as error:
            print(
                f"Ошибка запроса вакансий (employer_id={employer_id}, "
                f"page={page}): {error}"
            )
            break

        items = data.get("items", [])
        all_items.extend(items)

        page += 1
        if page >= data.get("pages", 1) or not items:
            break
        time.sleep(0.3)

    return all_items


def fetch_all_vacancies(
    company_names: List[str] = COMPANY_NAMES,
) -> List[Dict[str, Any]]:
    """Собирает вакансии всех компаний из списка COMPANY_NAMES.

    Returns:
        Список вакансий в сыром формате hh.ru.
    """
    all_vacancies: List[Dict[str, Any]] = []

    for idx, name in enumerate(company_names, start=1):
        print(f"Компания {idx}/{len(company_names)}: {name}...")
        employer = get_employer_info(name)

        if employer is None:
            print("  Компания не найдена — пропускаю.")
            continue

        vacancies = fetch_vacancies_for_employer(employer["id"])
        print(f"  ID: {employer['id']}, вакансий найдено: {len(vacancies)}")
        all_vacancies.extend(vacancies)
        time.sleep(0.3)

    return all_vacancies


if __name__ == "__main__":
    vacancies = fetch_all_vacancies()
    print(f"\nВсего получено вакансий: {len(vacancies)}")
    for vacancy in vacancies[:3]:
        print(vacancy["id"], vacancy["name"], vacancy["employer"]["name"])
