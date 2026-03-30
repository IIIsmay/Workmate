from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Iterable

from reports import REPORT_REGISTRY, ReportError


def configure_output_encoding() -> None:
    """
    Принудительно выставляем UTF-8 для stdout/stderr.
    Это важно для корректной работы тестов на Windows, где subprocess
    читает вывод в encoding='utf-8'.
    """
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Формирует отчёты по данным о подготовке студентов к экзаменам."
    )
    parser.add_argument(
        "--files",
        nargs="+",
        required=True,
        help="Список путей до CSV-файлов с данными.",
    )
    parser.add_argument(
        "--report",
        required=True,
        choices=sorted(REPORT_REGISTRY.keys()),
        help="Название отчёта для построения.",
    )
    return parser


def validate_files(file_paths: Iterable[str]) -> list[Path]:
    validated_paths: list[Path] = []

    for raw_path in file_paths:
        path = Path(raw_path)

        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {path}")

        if not path.is_file():
            raise FileNotFoundError(f"Указанный путь не является файлом: {path}")

        validated_paths.append(path)

    return validated_paths


def read_rows(paths: Iterable[Path]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    for path in paths:
        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames is None:
                raise ReportError(f"Файл пустой или не содержит заголовок: {path}")

            for row in reader:
                rows.append(row)

    return rows


def render_table(headers: list[str], rows: list[list[object]]) -> str:
    try:
        from tabulate import tabulate
    except ImportError:
        return render_plain_table(headers, rows)

    return tabulate(rows, headers=headers, tablefmt="grid")


def render_plain_table(headers: list[str], rows: list[list[object]]) -> str:
    string_headers = [str(header) for header in headers]
    string_rows = [[str(cell) for cell in row] for row in rows]

    widths = []
    for index, header in enumerate(string_headers):
        max_width = len(header)
        for row in string_rows:
            max_width = max(max_width, len(row[index]))
        widths.append(max_width)

    def border(fill: str = "-") -> str:
        return "+" + "+".join(fill * (width + 2) for width in widths) + "+"

    def format_row(values: list[str]) -> str:
        cells = [
            f" {value.ljust(widths[index])} "
            for index, value in enumerate(values)
        ]
        return "|" + "|".join(cells) + "|"

    lines = [border("-"), format_row(string_headers), border("=")]

    for row in string_rows:
        lines.append(format_row(row))
        lines.append(border("-"))

    return "\n".join(lines)


def main() -> int:
    configure_output_encoding()
    parser = build_parser()
    args = parser.parse_args()

    try:
        file_paths = validate_files(args.files)
        rows = read_rows(file_paths)

        report_builder = REPORT_REGISTRY[args.report]
        report = report_builder.build(rows)

        print(render_table(report.headers, report.rows))
        return 0

    except (FileNotFoundError, ReportError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())