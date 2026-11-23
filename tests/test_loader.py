from pathlib import Path

import pytest

from src.loader import DataValidationError, load_channel, load_messages


def test_invalid_channel_csv_is_reported(tmp_path: Path):
    path = tmp_path / "channel.csv"
    path.write_text("speed_bps,propagation_delay_ms,processing_delay_ms\nno,0.1,0.2\n", encoding="utf-8")
    with pytest.raises(DataValidationError, match="speed_bps"):
        load_channel(path)


def test_empty_messages_csv_is_reported(tmp_path: Path):
    path = tmp_path / "messages.csv"
    path.write_text("name,priority,size_bits,period_ms,deadline_ms\n", encoding="utf-8")
    with pytest.raises(DataValidationError, match="пустым"):
        load_messages(path)


def test_missing_name_column_is_reported(tmp_path: Path):
    path = tmp_path / "messages.csv"
    path.write_text(
        "priority,size_bits,period_ms,deadline_ms\n1,100,10,2\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="отсутствует обязательный столбец 'name'"):
        load_messages(path)


def test_duplicate_message_names_are_reported(tmp_path: Path):
    path = tmp_path / "messages.csv"
    path.write_text(
        "name,priority,size_bits,period_ms,deadline_ms\nM,1,100,10,2\nM,2,100,20,3\n",
        encoding="utf-8",
    )
    with pytest.raises(DataValidationError, match="повторяется"):
        load_messages(path)

