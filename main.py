"""Консольный запуск практической работы №4."""

from pathlib import Path

from src.calculations import (
    arbitration_time,
    delivery_delay,
    jitter,
    meets_deadline,
    transmission_time,
)
from src.loader import DataValidationError, load_channel, load_messages


def _format(value: float) -> str:
    return f"{value:.3f}"


def main() -> int:
    root = Path(__file__).resolve().parent
    try:
        channel = load_channel(root / "data" / "channel.csv")
        messages = load_messages(root / "data" / "messages.csv")
        base_delays = [delivery_delay(message, channel) for message in messages]
        arbitration_delays = [arbitration_time(message, messages, channel) for message in messages]
    except (DataValidationError, ValueError) as error:
        print(f"Ошибка исходных данных: {error}")
        return 1

    print("Практическая работа №4. Вариант 2 - промышленная сеть контроллеров")
    print("\nПараметры канала:")
    print(f"  скорость: {channel.speed_bps} бит/с")
    print(f"  распространение: {_format(channel.propagation_delay_ms)} мс")
    print(f"  обработка на узле: {_format(channel.processing_delay_ms)} мс")

    print("\nСообщения и расчет временных характеристик (время в мс):")
    headers = ("Сообщение", "Приор.", "Биты", "Период", "Дедлайн", "Передача", "Без конкур.", "Арбитраж", "Итог")
    print(" | ".join(headers))
    print("-" * 128)
    for message, base, with_arbitration in zip(messages, base_delays, arbitration_delays):
        result = "да" if meets_deadline(message, with_arbitration) else "нет"
        print(
            f"{message.name:15} | {message.priority:6} | {message.size_bits:4} | "
            f"{message.period_ms:6.1f} | {message.deadline_ms:8.1f} | "
            f"{_format(transmission_time(message, channel)):8} | {_format(base):10} | "
            f"{_format(with_arbitration):9} | {result}"
        )

    print("\nВлияние арбитража:")
    for message, base, with_arbitration in zip(messages, base_delays, arbitration_delays):
        print(f"  {message.name}: ожидание в очереди до {_format(with_arbitration - base)} мс")

    print(f"\nДжиттер базовых задержек: {_format(jitter(base_delays))} мс")
    print(f"Джиттер с арбитражем: {_format(jitter(arbitration_delays))} мс")
    failed = [message.name for message, delay in zip(messages, arbitration_delays) if not meets_deadline(message, delay)]
    if failed:
        print(f"Заключение: дедлайн нарушен для сообщений: {', '.join(failed)}.")
    else:
        print("Заключение: все сообщения укладываются в дедлайны в принятой модели.")
    print("Расчет точен для выбранного гиперпериода и допущений из docs/assumptions.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

