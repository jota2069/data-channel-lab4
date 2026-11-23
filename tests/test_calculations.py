from pathlib import Path

import pytest

from src.calculations import (
    arbitration_time,
    delivery_delay,
    delivery_samples,
    jitter,
    meets_deadline,
    transmission_time,
)
from src.loader import load_channel, load_messages
from src.models import Channel, Message


CHANNEL = Channel(500_000, 0.1, 0.2)


def test_transmission_time_uses_bits_per_second():
    message = Message("M1", 1, 1000, 10, 10)
    assert transmission_time(message, CHANNEL) == pytest.approx(2.0)


def test_delivery_delay_adds_channel_delays():
    message = Message("M1", 1, 1000, 10, 10)
    assert delivery_delay(message, CHANNEL) == pytest.approx(2.3)


def test_higher_priority_message_is_served_first():
    low = Message("low", 2, 2000, 20, 10)
    high = Message("high", 1, 1000, 20, 10)
    assert arbitration_time(high, [low, high], CHANNEL) < arbitration_time(low, [low, high], CHANNEL)


def test_periodic_arrivals_are_all_considered():
    target = Message("target", 2, 1000, 10, 10)
    blocker = Message("blocker", 1, 1000, 20, 10)
    assert arbitration_time(target, [target, blocker], CHANNEL) == pytest.approx(4.3)


def test_repeated_high_priority_arrivals_delay_waiting_frame():
    high = Message("high", 1, 1000, 4, 20)
    middle = Message("middle", 2, 2500, 20, 20)
    low = Message("low", 3, 500, 20, 20)
    # Средний кадр идет с 2 до 7 мс. Старшие выпуски в 4 и 8 мс
    # занимают канал с 7 до 11 мс, после чего младший кадр идет до 12 мс.
    assert arbitration_time(low, [high, middle, low], CHANNEL) == pytest.approx(12.3)


def test_high_priority_waits_for_non_preemptive_frame():
    low = Message("low", 2, 8000, 20, 20)
    high = Message("high", 1, 1000, 10, 20)
    assert arbitration_time(high, [low, high], CHANNEL) == pytest.approx(10.3)


def test_jitter_is_range_and_rejects_empty():
    assert jitter([2.3, 4.3, 8.3]) == pytest.approx(6.0)
    with pytest.raises(ValueError):
        jitter([])


def test_status_update_jitter_uses_both_releases():
    data = Path(__file__).resolve().parents[1] / "data"
    messages = load_messages(data / "messages.csv")
    channel = load_channel(data / "channel.csv")
    status = next(message for message in messages if message.name == "StatusUpdate")

    delays = delivery_samples(messages, channel)[status]
    assert delays == pytest.approx([4.8, 3.6])
    assert jitter(delays) == pytest.approx(1.2)


def test_deadline_boundary_and_violation():
    message = Message("M1", 1, 1000, 10, 2.3)
    assert meets_deadline(message, 2.3)
    assert not meets_deadline(message, 2.31)


@pytest.mark.parametrize(
    ("deadline", "expected"),
    [("2.3", True), ("2.2999999999999999999", False)],
    ids=["equal", "real-overrun"],
)
def test_calculated_delivery_against_csv_deadline(tmp_path, deadline, expected):
    path = tmp_path / "messages.csv"
    path.write_text(
        f"name,priority,size_bits,period_ms,deadline_ms\nM1,1,1000,10,{deadline}\n",
        encoding="utf-8",
    )
    messages = load_messages(path)
    msg = messages[0]
    assert meets_deadline(msg, arbitration_time(msg, messages, CHANNEL)) is expected


def test_zero_sized_message_is_rejected_by_loader(tmp_path):
    path = tmp_path / "messages.csv"
    path.write_text("name,priority,size_bits,period_ms,deadline_ms\nM,1,0,10,2\n", encoding="utf-8")
    from src.loader import DataValidationError

    with pytest.raises(DataValidationError):
        load_messages(path)

