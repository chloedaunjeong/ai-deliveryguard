"""Record schema and validation.

Every record type shares the same core fields, so Splunk can search across all
of them with one set of field names. Each type then adds a few of its own.
"""
from __future__ import annotations

import pandas as pd

from . import config

COMMON_FIELDS = [
    "project_id",
    "record_type",
    "record_id",
    "workstream",
    "title",
    "status",
    "owner",
    "due_date",
    "updated_at",
    "business_impact",
    "next_action",
    "decision_required",
    "simulated",
]

EXTRA_FIELDS = {
    "milestone": ["planned_date", "forecast_date", "actual_date", "is_launch", "depends_on"],
    "budget": ["category", "planned_usd", "actual_usd"],
    "risk": ["likelihood", "impact", "mitigation"],
    "issue": ["severity", "linked_record_id"],
    "action": ["linked_record_id"],
    "decision": ["options", "decided_option", "decided_by"],
}

DATE_FIELDS = ["due_date", "updated_at", "planned_date", "forecast_date", "actual_date"]


def fields_for(record_type: str) -> list[str]:
    return COMMON_FIELDS + EXTRA_FIELDS[record_type]


class ValidationError(Exception):
    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__(f"{len(problems)} problem(s):\n- " + "\n- ".join(problems))


def _blank(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == ""


def validate(tables: dict[str, pd.DataFrame]) -> list[str]:
    """Return a list of problems. An empty list means the data is valid."""
    problems: list[str] = []
    seen_ids: set[str] = set()
    all_ids = {rid for df in tables.values() for rid in df.get("record_id", [])}

    for record_type, df in tables.items():
        if record_type not in config.STATUSES:
            problems.append(f"unknown record type '{record_type}'")
            continue
        missing = [c for c in fields_for(record_type) if c not in df.columns]
        if missing:
            problems.append(f"{record_type}: missing columns {missing}")
            continue

        for _, row in df.iterrows():
            rid = row["record_id"]
            where = f"{record_type} {rid}"
            if rid in seen_ids:
                problems.append(f"{where}: duplicate record_id")
            seen_ids.add(rid)

            if row["record_type"] != record_type:
                problems.append(f"{where}: record_type is '{row['record_type']}'")
            if row["project_id"] != config.PROJECT_ID:
                problems.append(f"{where}: unknown project_id '{row['project_id']}'")
            if row["workstream"] not in config.WORKSTREAMS:
                problems.append(f"{where}: unknown workstream '{row['workstream']}'")
            if row["status"] not in config.STATUSES[record_type]:
                problems.append(f"{where}: status '{row['status']}' not allowed")
            if str(row["simulated"]).lower() != "true":
                problems.append(f"{where}: simulated must be true (this project holds no real data)")
            # Rule: nothing without an owner. This is the sponsor's core complaint.
            if _blank(row["owner"]):
                problems.append(f"{where}: no owner")

            for col in DATE_FIELDS:
                if col in df.columns and not _blank(row[col]):
                    if pd.isna(pd.to_datetime(row[col], errors="coerce")):
                        problems.append(f"{where}: {col} '{row[col]}' is not a date")

            if record_type == "risk":
                for col in ("likelihood", "impact"):
                    if not (1 <= int(row[col]) <= 5):
                        problems.append(f"{where}: {col} must be 1 to 5")
            if record_type == "milestone":
                if row["status"] == "done" and _blank(row["actual_date"]):
                    problems.append(f"{where}: done but no actual_date")
                if row["status"] != "done" and _blank(row["forecast_date"]):
                    problems.append(f"{where}: open milestone needs a forecast_date")
                for dep in str(row["depends_on"] or "").split(";"):
                    if dep.strip() and dep.strip() not in all_ids:
                        problems.append(f"{where}: depends_on unknown record '{dep}'")
            if record_type in ("issue", "action"):
                link = row["linked_record_id"]
                if not _blank(link) and link not in all_ids:
                    problems.append(f"{where}: linked_record_id unknown record '{link}'")
            if record_type == "budget" and float(row["planned_usd"]) < 0:
                problems.append(f"{where}: planned_usd is negative")

    launches = tables.get("milestone", pd.DataFrame()).get("is_launch", pd.Series(dtype=str))
    if (launches.astype(str).str.lower() == "true").sum() != 1:
        problems.append("milestone: exactly one launch milestone is required")
    return problems


def assert_valid(tables: dict[str, pd.DataFrame]) -> None:
    problems = validate(tables)
    if problems:
        raise ValidationError(problems)
