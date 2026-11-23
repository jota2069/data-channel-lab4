"""Модели исходных данных лабораторной работы."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Message:
    """Периодическое сообщение от промышленного контроллера."""

    name: str
    priority: int
    size_bits: int
    period_ms: float
    deadline_ms: Decimal | float


@dataclass(frozen=True)
class Channel:
    """Параметры общего канала связи."""

    speed_bps: int
    propagation_delay_ms: Decimal | float
    processing_delay_ms: Decimal | float

