"""Prueba de integración de `main.py update` sin red: scrapers y tipo de cambio simulados."""
import copy
from datetime import datetime, timezone

import pytest

import main
from costovida import config
from costovida.history import load_history


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@pytest.fixture()
def offline(tmp_path, monkeypatch, sample_json):
    snaps = {"maxipali": sample_json("maxipali"), "magnit": sample_json("magnit")}
    fx = sample_json("fx")

    def fake_scrape(store, args):
        d = copy.deepcopy(snaps[store])
        d["fetched_at"] = _now()
        return d

    monkeypatch.setattr(main, "_scrape_store", fake_scrape)
    monkeypatch.setattr("costovida.fx.fetch_rates", lambda **kw: {**fx, "fetched_at": _now()})
    monkeypatch.setattr("time.sleep", lambda *_: None)
    for name in ("RAW_DIR", "OUTPUT_DIR", "HISTORY_DIR", "DOCS_DIR"):
        monkeypatch.setattr(config, name, tmp_path / name)
    return snaps


def test_update_writes_history_and_dashboard(offline):
    main.main(["update"])
    h = load_history(config.HISTORY_DIR)
    assert len(h["serie"]) == 1 and h["serie"]["productos"].iloc[0] == 44
    assert (config.DOCS_DIR / "index.html").exists() and (config.DOCS_DIR / "reporte.html").exists()
    assert len(load_history(config.HISTORY_DIR, "regular")["serie"]) == 1


def test_update_aborts_and_keeps_history_when_a_store_is_blocked(offline, monkeypatch):
    main.main(["update"])
    before = (config.HISTORY_DIR / "serie.csv").read_text(encoding="utf-8")
    original = main._scrape_store

    def blocked(store, args):
        d = original(store, args)
        if store == "magnit":
            d["items"] = {k: [] for k in d["items"]}
        return d

    monkeypatch.setattr(main, "_scrape_store", blocked)
    with pytest.raises(SystemExit) as e:
        main.main(["update"])
    assert "magnit" in str(e.value)
    assert (config.HISTORY_DIR / "serie.csv").read_text(encoding="utf-8") == before
