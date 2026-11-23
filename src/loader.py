"""Загрузка и проверка данных канала из CSV-файлов."""

import csv
from decimal import Decimal, InvalidOperation
from math import isfinite
from pathlib import Path

from .models import Channel, Message


class DataValidationError(ValueError):
    """Ошибка в формате или значениях входных данных."""


def _number(row: dict[str, str], key: str, path: Path, line: int, number_type: type):
    try:
        value = number_type(row[key])
    except (KeyError, TypeError, ValueError, InvalidOperation) as error:
        raise DataValidationError(f"{path}, строка {line}: поле '{key}' должно быть числом") from error
    if (isinstance(value, Decimal) and not value.is_finite()) or (
        isinstance(value, float) and not isfinite(value)
    ):
        raise DataValidationError(f"{path}, строка {line}: поле '{key}' должно быть конечным")
    return value


def load_channel(path: str | Path) -> Channel:
    """Читает единственную строку channel.csv и проверяет параметры."""

    file_path = Path(path)
    try:
        with file_path.open(newline="", encoding="utf-8-sig") as file:
            rows = list(csv.DictReader(file))
    except OSError as error:
        raise DataValidationError(f"Не удалось открыть файл канала: {file_path}") from error
    if len(rows) != 1:
        raise DataValidationError(f"{file_path}: ожидается ровно одна строка с параметрами канала")
    row = rows[0]
    speed = _number(row, "speed_bps", file_path, 2, int)
    propagation = _number(row, "propagation_delay_ms", file_path, 2, Decimal)
    processing = _number(row, "processing_delay_ms", file_path, 2, Decimal)
    if speed <= 0:
        raise DataValidationError(f"{file_path}: скорость канала должна быть положительной")
    if propagation < 0 or processing < 0:
        raise DataValidationError(f"{file_path}: задержки не могут быть отрицательными")
    return Channel(speed, propagation, processing)


def load_messages(path: str | Path) -> list[Message]:
    """Читает сообщения из messages.csv и проверяет каждую строку."""

    file_path = Path(path)
    try:
        with file_path.open(newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is not None and "name" not in reader.fieldnames:
                raise DataValidationError(f"{file_path}: отсутствует обязательный столбец 'name'")
            rows = list(reader)
    except OSError as error:
        raise DataValidationError(f"Не удалось открыть файл сообщений: {file_path}") from error
    if not rows:
        raise DataValidationError(f"{file_path}: список сообщений не должен быть пустым")

    messages: list[Message] = []
    names: set[str] = set()
    for line, row in enumerate(rows, start=2):
        name = (row.get("name") or "").strip()
        if not name or name in names:
            raise DataValidationError(f"{file_path}, строка {line}: имя сообщения пустое или повторяется")
        names.add(name)
        priority = _number(row, "priority", file_path, line, int)
        size = _number(row, "size_bits", file_path, line, int)
        period = _number(row, "period_ms", file_path, line, float)
        deadline = _number(row, "deadline_ms", file_path, line, Decimal)
        if priority <= 0 or size <= 0 or period <= 0 or deadline <= 0:
            raise DataValidationError(
                f"{file_path}, строка {line}: приоритет, размер, период и дедлайн должны быть положительными"
            )
        messages.append(Message(name, priority, size, period, deadline))
    return messages

