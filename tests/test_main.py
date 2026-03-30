from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAIN_FILE = PROJECT_ROOT / "main.py"


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "student",
        "date",
        "coffee_spent",
        "sleep_hours",
        "study_hours",
        "mood",
        "exam",
    ]

    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run_script(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(MAIN_FILE), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=PROJECT_ROOT,
    )


def test_median_coffee_report_success(tmp_path: Path) -> None:
    file_one = tmp_path / "math.csv"
    file_two = tmp_path / "physics.csv"

    write_csv(
        file_one,
        [
            {
                "student": "Иван Кузнецов",
                "date": "2024-06-01",
                "coffee_spent": "600",
                "sleep_hours": "3.0",
                "study_hours": "15",
                "mood": "зомби",
                "exam": "Математика",
            },
            {
                "student": "Иван Кузнецов",
                "date": "2024-06-02",
                "coffee_spent": "650",
                "sleep_hours": "2.5",
                "study_hours": "17",
                "mood": "зомби",
                "exam": "Математика",
            },
            {
                "student": "Анна Белова",
                "date": "2024-06-01",
                "coffee_spent": "200",
                "sleep_hours": "7.0",
                "study_hours": "8",
                "mood": "норм",
                "exam": "Математика",
            },
        ],
    )

    write_csv(
        file_two,
        [
            {
                "student": "Иван Кузнецов",
                "date": "2024-06-03",
                "coffee_spent": "700",
                "sleep_hours": "2.0",
                "study_hours": "18",
                "mood": "не выжил",
                "exam": "Физика",
            },
            {
                "student": "Анна Белова",
                "date": "2024-06-02",
                "coffee_spent": "220",
                "sleep_hours": "6.5",
                "study_hours": "9",
                "mood": "устал",
                "exam": "Физика",
            },
            {
                "student": "Павел Новиков",
                "date": "2024-06-01",
                "coffee_spent": "450",
                "sleep_hours": "4.5",
                "study_hours": "11",
                "mood": "устал",
                "exam": "Физика",
            },
        ],
    )

    result = run_script(
        "--files",
        str(file_one),
        str(file_two),
        "--report",
        "median-coffee",
    )

    assert result.returncode == 0
    assert "student" in result.stdout
    assert "median_coffee" in result.stdout
    assert "Иван Кузнецов" in result.stdout
    assert "650" in result.stdout
    assert "Павел Новиков" in result.stdout
    assert "450" in result.stdout
    assert "Анна Белова" in result.stdout
    assert "210" in result.stdout


def test_files_are_aggregated_across_all_csvs(tmp_path: Path) -> None:
    file_one = tmp_path / "part1.csv"
    file_two = tmp_path / "part2.csv"

    write_csv(
        file_one,
        [
            {
                "student": "Тестовый Студент",
                "date": "2024-06-01",
                "coffee_spent": "100",
                "sleep_hours": "8.0",
                "study_hours": "5",
                "mood": "норм",
                "exam": "Математика",
            },
        ],
    )
    write_csv(
        file_two,
        [
            {
                "student": "Тестовый Студент",
                "date": "2024-06-02",
                "coffee_spent": "300",
                "sleep_hours": "7.0",
                "study_hours": "6",
                "mood": "норм",
                "exam": "Физика",
            },
            {
                "student": "Тестовый Студент",
                "date": "2024-06-03",
                "coffee_spent": "500",
                "sleep_hours": "6.0",
                "study_hours": "7",
                "mood": "устал",
                "exam": "Информатика",
            },
        ],
    )

    result = run_script(
        "--files",
        str(file_one),
        str(file_two),
        "--report",
        "median-coffee",
    )

    assert result.returncode == 0
    assert "Тестовый Студент" in result.stdout
    assert "300" in result.stdout


def test_missing_file_returns_error() -> None:
    result = run_script(
        "--files",
        "missing.csv",
        "--report",
        "median-coffee",
    )

    assert result.returncode == 1
    assert "Файл не найден" in result.stderr


def test_invalid_coffee_value_returns_error(tmp_path: Path) -> None:
    broken_file = tmp_path / "broken.csv"
    write_csv(
        broken_file,
        [
            {
                "student": "Иван Кузнецов",
                "date": "2024-06-01",
                "coffee_spent": "abc",
                "sleep_hours": "3.0",
                "study_hours": "15",
                "mood": "зомби",
                "exam": "Математика",
            },
        ],
    )

    result = run_script(
        "--files",
        str(broken_file),
        "--report",
        "median-coffee",
    )

    assert result.returncode == 1
    assert "Некорректное значение coffee_spent" in result.stderr


def test_negative_coffee_value_returns_error(tmp_path: Path) -> None:
    broken_file = tmp_path / "broken.csv"
    write_csv(
        broken_file,
        [
            {
                "student": "Иван Кузнецов",
                "date": "2024-06-01",
                "coffee_spent": "-100",
                "sleep_hours": "3.0",
                "study_hours": "15",
                "mood": "зомби",
                "exam": "Математика",
            },
        ],
    )

    result = run_script(
        "--files",
        str(broken_file),
        "--report",
        "median-coffee",
    )

    assert result.returncode == 1
    assert "не может быть отрицательным" in result.stderr


def test_missing_required_column_returns_error(tmp_path: Path) -> None:
    broken_file = tmp_path / "broken.csv"

    with broken_file.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "student",
                "date",
                "sleep_hours",
                "study_hours",
                "mood",
                "exam",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "student": "Иван Кузнецов",
                "date": "2024-06-01",
                "sleep_hours": "3.0",
                "study_hours": "15",
                "mood": "зомби",
                "exam": "Математика",
            }
        )

    result = run_script(
        "--files",
        str(broken_file),
        "--report",
        "median-coffee",
    )

    assert result.returncode == 1
    assert "отсутствуют обязательные колонки" in result.stderr


def test_script_works_with_sample_files_if_they_exist() -> None:
    sample_files = [
        PROJECT_ROOT / "math.csv",
        PROJECT_ROOT / "physics.csv",
        PROJECT_ROOT / "programming.csv",
    ]

    if not all(path.exists() for path in sample_files):
        pytest.skip("Локальные sample CSV файлы не найдены.")

    result = run_script(
        "--files",
        *(str(path) for path in sample_files),
        "--report",
        "median-coffee",
    )

    assert result.returncode == 0
    assert "Иван Кузнецов" in result.stdout