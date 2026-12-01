import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

RAW = ROOT / "data" / "raw"


@pytest.fixture()
def sample_stores():
    """Par de snapshots de ejemplo incluidos en el repo + su tipo de cambio."""
    from costovida.analysis import load_store
    from costovida.fx import load_rates
    cr = load_store("cr", sorted(RAW.glob("maxipali_*.json"))[-1])
    ru = load_store("ru", sorted(RAW.glob("magnit_*.json"))[-1])
    return cr, ru, load_rates(RAW)


@pytest.fixture()
def sample_json():
    def _load(prefix):
        return json.loads(sorted(RAW.glob(f"{prefix}_*.json"))[-1].read_text(encoding="utf-8"))
    return _load
