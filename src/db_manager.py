"""Класс DBManager для работы с данными в БД PostgreSQL."""
import os
from contextlib import closing
from typing import Any, List, Tuple

import psycopg2
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "dbname": os.getenv("DB_NAME"),
}


SALARY_EXPR = """
    CASE
        WHEN v.salary_from IS NOT NULL AND v.salary_to IS NOT NULL
            THEN (v.salary_from + v.salary_to) / 2
        ELSE COALESCE(v.salary_from, v.salary_to)
    END
"""


class DBManager:
    """Класс для получения данных о компаниях и вакансиях из БД."""

    def __init__(self) -> None:
        """Создаёт подключение к базе данных."""
        self.conn = psycopg2.connect(**DB_CONFIG)

    def close(self) -> None:
        """Закрывает подключение к базе данных."""
        self.conn.close()

    def get_companies_and_vacancies_count(self) -> List[Tuple[str, int]]:
        """Получает список компаний и количество вакансий каждой.

        Returns:
            Список кортежей: (название компании, количество вакансий).
        """
        with closing(self.conn.cursor()) as cursor:
            cursor.execute(
                """
                SELECT e.name, COUNT(v.vacancy_id)
                FROM employers e
                LEFT JOIN vacancies v ON v.employer_id = e.employer_id
                GROUP BY e.name
                ORDER BY COUNT(v.vacancy_id) DESC
                """
            )
            return cursor.fetchall()

    def get_all_vacancies(self) -> List[Tuple[str, str, Any, str]]:
        """Получает все вакансии с названием компании и зарплатой.

        Returns:
            Список кортежей: (компания, вакансия, зарплата, ссылка).
        """
        with closing(self.conn.cursor()) as cursor:
            cursor.execute(
                f"""
                SELECT e.name, v.name, {SALARY_EXPR}, v.url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                ORDER BY e.name
                """
            )
            return cursor.fetchall()

    def get_avg_salary(self) -> float | None:
        """Получает среднюю зарплату по всем вакансиям.

        Returns:
            Средняя зарплата или None, если данных нет.
        """
        with closing(self.conn.cursor()) as cursor:
            cursor.execute(
                f"""
                SELECT AVG({SALARY_EXPR})
                FROM vacancies v
                WHERE COALESCE(v.salary_from, v.salary_to) IS NOT NULL
                """
            )
            result = cursor.fetchone()[0]
            return round(float(result), 2) if result is not None else None

    def get_vacancies_with_higher_salary(
        self,
    ) -> List[Tuple[str, str, Any, str]]:
        """Получает вакансии с зарплатой выше средней по всем вакансиям.

        Returns:
            Список кортежей: (компания, вакансия, зарплата, ссылка).
        """
        avg_salary = self.get_avg_salary()
        if avg_salary is None:
            return []

        with closing(self.conn.cursor()) as cursor:
            cursor.execute(
                f"""
                SELECT e.name, v.name, {SALARY_EXPR}, v.url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                WHERE {SALARY_EXPR} > %s
                ORDER BY {SALARY_EXPR} DESC
                """,
                (avg_salary,),
            )
            return cursor.fetchall()

    def get_vacancies_with_keyword(
        self, keyword: str
    ) -> List[Tuple[str, str, Any, str]]:
        """Получает вакансии, в названии которых есть ключевое слово.

        Args:
            keyword: Слово для поиска, например 'python'.

        Returns:
            Список кортежей: (компания, вакансия, зарплата, ссылка).
        """
        with closing(self.conn.cursor()) as cursor:
            cursor.execute(
                f"""
                SELECT e.name, v.name, {SALARY_EXPR}, v.url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                WHERE v.name ILIKE %s
                ORDER BY e.name
                """,
                (f"%{keyword}%",),
            )
            return cursor.fetchall()
