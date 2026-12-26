"""Модуль для создания базы данных, таблиц и их заполнения данными."""
import os
from typing import Any, Dict, List

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "dbname": "postgres",
}


def create_database_and_tables() -> None:
    """Создаёт базу данных hh_vacancies_db и таблицы, если их ещё нет.

    Старые таблицы удаляются, чтобы схема всегда была актуальной.
    """
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.autocommit = True
        cursor = conn.cursor()

        db_name = os.getenv("DB_NAME")
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)
        )
        if not cursor.fetchone():
            print(f"База данных {db_name} не найдена. Создаю...")
            cursor.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name))
            )
            print(f"База данных {db_name} успешно создана!")
        else:
            print(f"База данных {db_name} уже существует.")

        cursor.close()
        conn.close()

        DB_CONFIG["dbname"] = db_name
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()

        cursor.execute("DROP TABLE IF EXISTS vacancy_skills")
        cursor.execute("DROP TABLE IF EXISTS skills")
        cursor.execute("DROP TABLE IF EXISTS vacancies")
        cursor.execute("DROP TABLE IF EXISTS employers")

        cursor.execute(
            """
            CREATE TABLE employers (
                employer_id bigint PRIMARY KEY,
                name varchar(255) NOT NULL,
                url varchar(255),
                open_vacancies integer
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE vacancies (
                vacancy_id bigint PRIMARY KEY,
                employer_id bigint NOT NULL REFERENCES employers(employer_id)
                    ON DELETE CASCADE,
                name varchar(255) NOT NULL,
                salary_from numeric,
                salary_to numeric,
                currency varchar(10),
                published_at timestamp,
                url varchar(500)
            )
            """
        )
        conn.commit()
        print("Таблицы employers и vacancies успешно созданы!")
        cursor.close()
    except Exception as error:
        print(f"Ошибка при создании БД: {error}")
    finally:
        if conn is not None:
            conn.close()


def save_employers_and_vacancies(
    employers: List[Dict[str, Any]], vacancies: List[Dict[str, Any]]
) -> None:
    """Заполняет таблицы данными о работодателях и вакансиях.

    Повторный запуск не создаёт дубликатов: используется ON CONFLICT.

    Args:
        employers: Список словарей с данными работодателей.
        vacancies: Список вакансий в формате hh.ru.
    """
    conn = None
    try:
        DB_CONFIG["dbname"] = os.getenv("DB_NAME")
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()

        for employer in employers:
            cursor.execute(
                """
                INSERT INTO employers (employer_id, name, url, open_vacancies)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (employer_id) DO NOTHING
                """,
                (
                    employer["id"],
                    employer["name"],
                    employer.get("alternate_url"),
                    employer.get("open_vacancies"),
                ),
            )

        for vacancy in vacancies:
            salary = vacancy.get("salary")
            salary_from = salary["from"] if salary else None
            salary_to = salary["to"] if salary else None
            currency = salary["currency"] if salary else None

            cursor.execute(
                """
                INSERT INTO vacancies (
                    vacancy_id, employer_id, name,
                    salary_from, salary_to, currency, published_at, url
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (vacancy_id) DO NOTHING
                """,
                (
                    vacancy["id"],
                    vacancy["employer"]["id"],
                    vacancy["name"],
                    salary_from,
                    salary_to,
                    currency,
                    vacancy.get("published_at"),
                    vacancy.get("alternate_url"),
                ),
            )

        conn.commit()
        cursor.execute("SELECT COUNT(*) FROM employers")
        employers_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM vacancies")
        vacancies_count = cursor.fetchone()[0]
        print(
            f"Данные сохранены: компаний — {employers_count}, "
            f"вакансий — {vacancies_count}."
        )
        cursor.close()
    except Exception as error:
        print(f"Ошибка при сохранении данных: {error}")
    finally:
        if conn is not None:
            conn.close()


def save_missing_employers(companies: List[Dict[str, Any]]) -> None:
    """Дополняет таблицу employers компаниями, по которым нет вакансий."""
    conn = None
    try:
        DB_CONFIG["dbname"] = os.getenv("DB_NAME")
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        for company in companies:
            cursor.execute(
                """
                INSERT INTO employers (employer_id, name, url, open_vacancies)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (employer_id) DO NOTHING
                """,
                (
                    company["id"],
                    company["name"],
                    company.get("url"),
                    company.get("open_vacancies"),
                ),
            )
        conn.commit()
        cursor.close()
    except Exception as error:
        print(f"Ошибка при добавлении компаний: {error}")
    finally:
        if conn is not None:
            conn.close()
