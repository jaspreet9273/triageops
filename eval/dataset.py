import json
from pathlib import Path

from eval.schemas import GoldenTicket

DEFAULT_GOLDEN_SET_PATH = Path(__file__).parent / "golden" / "triage_golden_set.json"


def load_golden_dataset(path: Path = DEFAULT_GOLDEN_SET_PATH) -> list[GoldenTicket]:
    with open(path) as f:
        raw_entries = json.load(f)
    return [GoldenTicket.model_validate(entry) for entry in raw_entries]
