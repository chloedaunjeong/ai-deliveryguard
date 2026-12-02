"""Settings shared by every step. Change them here, not inside scripts."""
from pathlib import Path
import json
import os

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "simulated"
OUTPUT_DIR = ROOT / "outputs"
EVENTS_DIR = OUTPUT_DIR / "events"
THRESHOLDS_FILE = ROOT / "config" / "thresholds.json"

SEED = 42

# The simulated project. Every record carries simulated=True.
PROJECT_ID = "PRJ-CALLCAMP-01"
PROJECT_NAME = "Call-campaign targeting model (simulated retail bank)"
# Status is always computed "as of" this simulated date, so results never
# depend on the day you run the code.
AS_OF = "2027-01-21"  # the day before the steering meeting where the gate result lands

# The six CPMAI phases are the workstreams.
WORKSTREAMS = [
    "business_understanding",
    "data_understanding",
    "data_preparation",
    "model_development",
    "model_evaluation",
    "operationalization",
]

# Allowed status values per record type.
STATUSES = {
    "milestone": {"planned", "in_progress", "done", "blocked"},
    "budget": {"booked"},
    "risk": {"open", "mitigating", "closed"},
    "issue": {"open", "resolved"},
    "action": {"open", "done"},
    "decision": {"pending", "made"},
}
RECORD_TYPES = list(STATUSES)

# Where Observatory writes its files. Used for the gate result and Claude API spend.
OBSERVATORY_DIR = Path(os.environ.get("OBSERVATORY_DIR", ROOT.parent / "ai-experiment-observatory"))


def load_thresholds(path: Path = THRESHOLDS_FILE) -> dict:
    with open(path) as f:
        return json.load(f)
