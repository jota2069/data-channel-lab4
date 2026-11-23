"""Модели исходных данных лабораторной работы."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Message:
    """Периодическое сообщение от промышленного контроллера."""

    name: str
    priority: int
    size_bits: int
    period_ms: float
    deadline_ms: float


@dataclass(frozen=True)
class Channel:
    """Параметры общего канала связи."""

    speed_bps: int
    propagation_delay_ms: float
    processing_delay_ms: float

