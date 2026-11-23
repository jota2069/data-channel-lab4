"""Расчет временных характеристик сообщений в канале."""

from math import gcd
from functools import reduce

from .models import Channel, Message


def transmission_time(msg: Message, channel: Channel) -> float:
    """Возвращает время передачи в миллисекундах: биты / (бит/с) * 1000."""

    return msg.size_bits / channel.speed_bps * 1000


def delivery_delay(msg: Message, channel: Channel) -> float:
    """Задержка без конкуренции: передача + распространение + обработка."""

    return (
        transmission_time(msg, channel)
        + channel.propagation_delay_ms
        + channel.processing_delay_ms
    )


def _hyperperiod(messages: list[Message]) -> int:
    """Находит гиперпериод для целочисленных периодов в миллисекундах."""

    periods = [int(message.period_ms) for message in messages]
    if any(period != message.period_ms for period, message in zip(periods, messages)):
        raise ValueError("Для расписания периоды должны быть целыми миллисекундами")
    return reduce(lambda a, b: a * b // gcd(a, b), periods)


def arbitration_time(msg: Message, all_msgs: list[Message], channel: Channel) -> float:
    """Возвращает наихудшее время доставки msg на одном гиперпериоде.

    Расписание моделирует непустой канал с невытесняющей передачей. Новые
    поступления во время передачи не прерывают кадр, а после освобождения канала
    обслуживаются по приоритету и времени поступления.
    """

    if msg not in all_msgs:
        raise ValueError("Целевое сообщение должно входить в список сообщений")
    if not all_msgs:
        raise ValueError("Список сообщений не должен быть пустым")

    horizon = _hyperperiod(all_msgs)
    arrivals = [
        (round(index * message.period_ms, 9), order, message)
        for order, message in enumerate(all_msgs)
        for index in range(int(horizon / message.period_ms))
    ]
    arrivals.sort(key=lambda item: (item[0], item[1]))

    queue: list[tuple[float, int, Message]] = []
    next_arrival = 0
    now = 0.0
    target_delays: list[float] = []
    while next_arrival < len(arrivals) or queue:
        if not queue and next_arrival < len(arrivals) and now < arrivals[next_arrival][0]:
            now = arrivals[next_arrival][0]
        while next_arrival < len(arrivals) and arrivals[next_arrival][0] <= now + 1e-9:
            queue.append(arrivals[next_arrival])
            next_arrival += 1
        if not queue:
            continue

        release, order, selected = min(queue, key=lambda item: (item[2].priority, item[0], item[1]))
        queue.remove((release, order, selected))
        finish = now + transmission_time(selected, channel)
        if selected == msg:
            target_delays.append(
                finish - release + channel.propagation_delay_ms + channel.processing_delay_ms
            )
        now = finish

    return max(target_delays)


def jitter(delays: list[float]) -> float:
    """Разброс задержек: максимум минус минимум."""

    if not delays:
        raise ValueError("Для вычисления джиттера нужен хотя бы один результат")
    return max(delays) - min(delays)


def meets_deadline(msg: Message, deadline: float) -> bool:
    """Проверяет, не превышает ли рассчитанная задержка дедлайн сообщения."""

    return deadline <= msg.deadline_ms

