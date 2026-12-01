from datetime import datetime, timedelta, timezone

import pandas as pd

from costovida.analysis import build_tables
from costovida.history import check_fresh, coverage, import_snapshots, load_history, record_run
from tests.conftest import RAW  # noqa: F401


def test_record_run_is_idempotent_and_ordered(tmp_path, sample_stores):
    cr, ru, fx = sample_stores
    t = build_tables(cr, ru, fx)
    record_run(t, cr, ru, fx, "actual", tmp_path, run_date="2026-10-18")
    record_run(t, cr, ru, fx, "actual", tmp_path, run_date="2026-10-25")
    record_run(t, cr, ru, fx, "actual", tmp_path, run_date="2026-10-18")   # repetir no duplica
    h = load_history(tmp_path, "actual")
    assert h["serie"]["fecha"].tolist() == ["2026-10-18", "2026-10-25"]
    assert h["productos"].groupby("fecha").size().tolist() == [45, 45]
    assert abs(h["serie"]["dif_pct"].iloc[0] - (-30.3)) < 0.1


def test_modes_are_kept_apart(tmp_path, sample_stores):
    cr, ru, fx = sample_stores
    for mode in ("actual", "regular"):
        record_run(build_tables(cr, ru, fx, price_mode=mode), cr, ru, fx, mode, tmp_path, run_date="2026-10-18")
    a, r = load_history(tmp_path, "actual")["serie"], load_history(tmp_path, "regular")["serie"]
    assert len(a) == len(r) == 1 and a["cr_usd"].iloc[0] != r["cr_usd"].iloc[0]


def test_import_snapshots_builds_history_from_sample(tmp_path):
    done = import_snapshots(RAW, tmp_path, log=lambda *_: None)
    assert "2026-10-18" in done
    assert (tmp_path / "serie.csv").exists()


def test_check_fresh_flags_stale_and_mismatched_data(sample_stores):
    cr, ru, fx = sample_stores
    now = datetime(2026, 10, 19, 6, 0, tzinfo=timezone.utc)
    assert check_fresh(cr, ru, fx, now=now) == []
    late = now + timedelta(days=10)
    assert any("MaxiPalí" in i for i in check_fresh(cr, ru, fx, now=late))
    ru.snapshot = {**ru.snapshot, "fetched_at": "2026-09-01T10:00:00Z"}   # Kazán viejo, CR nuevo
    assert any("separados" in i for i in check_fresh(cr, ru, fx, now=now, max_age_h=10_000))


def test_coverage(sample_json):
    snap = sample_json("maxipali")
    assert coverage(snap) > 0.9
    snap["items"] = {k: [] for k in snap["items"]}
    assert coverage(snap) == 0
