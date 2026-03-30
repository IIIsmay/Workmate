from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Protocol


class ReportError(Exception):
    """Ошибка формирования отчёта."""


@dataclass(frozen=True)
class ReportResult:
    headers: list[str]
    rows: list[list[object]]


class ReportBuilder(Protocol):
    name: str

    def build(self, rows: list[dict[str, str]]) -> ReportResult:
        ...


class MedianCoffeeReport:
    name = "median-coffee"
    REQUIRED_COLUMNS = {"student", "coffee_spent"}

    def build(self, rows: list[dict[str, str]]) -> ReportResult:
        self._validate_rows(rows)

        grouped: dict[str, list[int]] = {}

        for row in rows:
            student = row["student"].strip()
            if not student:
                raise ReportError(f"Пустое имя студента в строке: {row!r}")

            coffee_spent = self._parse_coffee_spent(row["coffee_spent"], row)
            grouped.setdefault(student, []).append(coffee_spent)

        result_rows = [
            [student, self._normalize_median(median(values))]
            for student, values in grouped.items()
        ]
        result_rows.sort(key=lambda item: (-item[1], item[0]))

        return ReportResult(
            headers=["student", "median_coffee"],
            rows=result_rows,
        )

    def _validate_rows(self, rows: list[dict[str, str]]) -> None:
        if not rows:
            raise ReportError("Не передано ни одной записи для формирования отчёта.")

        first_row_columns = set(rows[0].keys())
        missing_columns = self.REQUIRED_COLUMNS - first_row_columns
        if missing_columns:
            missing_columns_text = ", ".join(sorted(missing_columns))
            raise ReportError(
                f"В CSV отсутствуют обязательные колонки: {missing_columns_text}"
            )

    @staticmethod
    def _parse_coffee_spent(value: str, row: dict[str, str]) -> int:
        try:
            parsed_value = int(value)
        except (TypeError, ValueError) as error:
            raise ReportError(
                f"Некорректное значение coffee_spent: {value!r} в строке {row!r}"
            ) from error

        if parsed_value < 0:
            raise ReportError(
                f"Значение coffee_spent не может быть отрицательным: {parsed_value}"
            )

        return parsed_value

    @staticmethod
    def _normalize_median(value: int | float) -> int | float:
        numeric_value = float(value)
        if numeric_value.is_integer():
            return int(numeric_value)
        return numeric_value


REPORT_REGISTRY: dict[str, ReportBuilder] = {
    MedianCoffeeReport.name: MedianCoffeeReport(),
}