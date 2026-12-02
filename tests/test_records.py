"""The generator is reproducible and the validator catches bad records."""
import pandas as pd
import pytest

from deliveryguard.generate import build_tables, read_tables, write_tables
from deliveryguard.schema import validate


def test_same_seed_same_records(tables):
    again = build_tables()
    for t in tables:
        pd.testing.assert_frame_equal(tables[t], again[t])


def test_baseline_is_valid_and_all_simulated(tables):
    assert validate(tables) == []
    for df in tables.values():
        assert (df["simulated"] == "true").all()


def test_csv_round_trip_stays_valid(tables, tmp_path):
    write_tables(tables, tmp_path)
    assert validate(read_tables(tmp_path)) == []


@pytest.mark.parametrize("table,col,value,expected", [
    ("risk", "owner", "", "no owner"),
    ("milestone", "status", "nearly_done", "not allowed"),
    ("action", "due_date", "next week", "not a date"),
    ("budget", "simulated", "false", "simulated must be true"),
    ("risk", "likelihood", "9", "1 to 5"),
    ("action", "linked_record_id", "R-99", "unknown record"),
])
def test_validator_catches(tables, table, col, value, expected):
    tables[table].loc[0, col] = value
    problems = validate(tables)
    assert any(expected in p for p in problems), problems


def test_validator_catches_duplicate_ids(tables):
    tables["action"].loc[1, "record_id"] = tables["action"].loc[0, "record_id"]
    assert any("duplicate" in p for p in validate(tables))
