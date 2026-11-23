import pytest

from src.calculations import (
    arbitration_time,
    delivery_delay,
    jitter,
    meets_deadline,
    transmission_time,
)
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


def test_high_priority_waits_for_non_preemptive_frame():
    low = Message("low", 2, 8000, 20, 20)
    high = Message("high", 1, 1000, 10, 20)
    assert arbitration_time(high, [low, high], CHANNEL) == pytest.approx(10.3)


def test_jitter_is_range_and_rejects_empty():
    assert jitter([2.3, 4.3, 8.3]) == pytest.approx(6.0)
    with pytest.raises(ValueError):
        jitter([])


def test_deadline_boundary_and_violation():
    message = Message("M1", 1, 1000, 10, 2.3)
    assert meets_deadline(message, 2.3)
    assert not meets_deadline(message, 2.31)


def test_zero_sized_message_is_rejected_by_loader(tmp_path):
    path = tmp_path / "messages.csv"
    path.write_text("name,priority,size_bits,period_ms,deadline_ms\nM,1,0,10,2\n", encoding="utf-8")
    from src.loader import DataValidationError, load_messages

    with pytest.raises(DataValidationError):
        load_messages(path)

