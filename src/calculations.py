
"""расчет временных характеристик сообщений в канале"""

from fractions import Fraction
from math import lcm

from .models import Channel, Message


def transmission_time(msg: Message, channel: Channel) -> Fraction:
    """возвращает время передачи в миллисекундах: биты / (бит/с) * 1000"""

    return Fraction(msg.size_bits * 1000, channel.speed_bps)


def _channel_delay(channel: Channel) -> Fraction:
    # Берем десятичные значения задержек без двоичной погрешности float.
    return Fraction(str(channel.propagation_delay_ms)) + Fraction(str(channel.processing_delay_ms))


def delivery_delay(msg: Message, channel: Channel) -> Fraction:
    """задержка без конкуренции: передача + распространение + обработка"""

    return transmission_time(msg, channel) + _channel_delay(channel)


def _hyperperiod(messages: list[Message]) -> int:
    """находит гиперпериод для целочисленных периодов в миллисекундах"""

    periods = [int(message.period_ms) for message in messages]
    if any(period != message.period_ms for period, message in zip(periods, messages)):
        raise ValueError("Для расписания периоды должны быть целыми миллисекундами")
    return lcm(*periods)


def delivery_samples(
    all_msgs: list[Message], channel: Channel
) -> dict[Message, list[Fraction]]:
    """возвращает задержки всех выпусков каждого типа за один гиперпериод"""

    if not all_msgs:
        raise ValueError("Список сообщений не должен быть пустым")

    horizon = _hyperperiod(all_msgs)
    arrivals = [
        (release, order, message)
        for order, message in enumerate(all_msgs)
        for release in range(0, horizon, int(message.period_ms))
    ]
    arrivals.sort(key=lambda item: (item[0], item[1]))

    queue: list[tuple[int, int, Message]] = []
    next_arrival = 0
    now = Fraction(0)
    delays: dict[Message, list[Fraction]] = {message: [] for message in all_msgs}
    channel_delay = _channel_delay(channel)

    while next_arrival < len(arrivals) or queue:
        if not queue and next_arrival < len(arrivals) and now < arrivals[next_arrival][0]:
            now = Fraction(arrivals[next_arrival][0])

        while next_arrival < len(arrivals) and arrivals[next_arrival][0] <= now:
            queue.append(arrivals[next_arrival])
            next_arrival += 1

        release, order, selected = min(
            queue,
            key=lambda item: (item[2].priority, item[0], item[1])
        )
        queue.remove((release, order, selected))

        # Канал занят до конца передачи. Задержки на узле канал не занимают.
        finish = now + transmission_time(selected, channel)
        delays[selected].append(finish - release + channel_delay)
        now = finish

    return delays


def arbitration_time(msg: Message, all_msgs: list[Message], channel: Channel) -> Fraction:
    """расчет задержки по формуле из конспекта с учетом приоритетов"""

    if msg not in all_msgs:
        raise ValueError("Целевое сообщение должно входить в список сообщений")

    own_time = transmission_time(msg, channel)

    higher_priority_time = sum(
        (
            transmission_time(other, channel)
            for other in all_msgs
            if other.priority < msg.priority
        ),
        Fraction(0)
    )

    return own_time + higher_priority_time + _channel_delay(channel)


def jitter(delays: list[Fraction] | list[float]) -> Fraction | float:
    """разброс задержек: максимум минус минимум"""

    if not delays:
        raise ValueError("Для вычисления джиттера нужен хотя бы один результат")
    return max(delays) - min(delays)


def meets_deadline(msg: Message, deadline: Fraction | float) -> bool:
    """сравнивает полную задержку с дедлайном, включая равенство"""

    return Fraction(str(deadline)) <= Fraction(str(msg.deadline_ms))
