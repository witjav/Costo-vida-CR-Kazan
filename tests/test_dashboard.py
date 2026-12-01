import pandas as pd

from costovida.dashboard import S, build_html, constant_basket, line_chart, movers, write_dashboard
from costovida.history import import_snapshots, load_history
from tests.conftest import RAW


def _history_with(tmp_path, n=4):
    """Historial de prueba: repite el snapshot de ejemplo con precios que se mueven un poco."""
    import_snapshots(RAW, tmp_path, modes=("actual",), log=lambda *_: None)
    s = pd.read_csv(tmp_path / "serie.csv", encoding="utf-8-sig", dtype={"fecha": str})
    c = pd.read_csv(tmp_path / "categorias.csv", encoding="utf-8-sig", dtype={"fecha": str})
    p = pd.read_csv(tmp_path / "productos.csv", encoding="utf-8-sig", dtype={"fecha": str})
    S_, C_, P_ = [s], [c], [p]
    for i in range(1, n):
        d = f"2026-10-{18 + 7 * i:02d}" if i < 2 else f"2026-11-{(i - 2) * 7 + 1:02d}"
        s2, c2, p2 = s.copy(), c.copy(), p.copy()
        for df in (s2, c2, p2):
            df["fecha"] = d
        p2["ru_precio_unit_rub"] *= 1 + 0.01 * i
        p2["ru_precio_unit_usd"] *= 1 + 0.01 * i
        s2["usd_rub"] *= 1 - 0.005 * i
        if i == n - 1:   # en la última medición, 'leche' cambia de marca
            p2.loc[p2["id"] == "leche", "cr_producto"] = "Otra marca"
        S_.append(s2); C_.append(c2); P_.append(p2)
    pd.concat(S_).to_csv(tmp_path / "serie.csv", index=False, encoding="utf-8-sig")
    pd.concat(C_).to_csv(tmp_path / "categorias.csv", index=False, encoding="utf-8-sig")
    pd.concat(P_).to_csv(tmp_path / "productos.csv", index=False, encoding="utf-8-sig")
    return load_history(tmp_path)


def test_every_dashboard_string_has_three_languages():
    for key, d in S.items():
        assert {"es", "en", "ru"} <= set(d), key


def test_dashboard_with_single_measurement(tmp_path):
    import_snapshots(RAW, tmp_path, modes=("actual",), log=lambda *_: None)
    html = build_html(load_history(tmp_path))
    assert html.count("<svg") == 15 and "Cost of living" in html and "Стоимость жизни" in html


def test_dashboard_with_several_measurements(tmp_path):
    h = _history_with(tmp_path / "h", n=4) if (tmp_path / "h").mkdir() is None else None
    const, n = constant_basket(h["productos"])
    assert len(const) == 4 and n >= 40
    mv = movers(h["productos"], top=100)
    assert mv is not None and bool(mv["chg_cr"].any())          # 'leche' cambió de marca y se marca
    html = build_html(h)
    assert "<path" in html and "Otra marca" not in html


def test_write_dashboard_outputs_files(tmp_path):
    hist = tmp_path / "hist"; hist.mkdir()
    import_snapshots(RAW, hist, modes=("actual",), log=lambda *_: None)
    out = write_dashboard(hist, tmp_path / "docs", link_report=False)
    assert out.exists() and (tmp_path / "docs" / "img" / "canasta_es.svg").exists()
    assert (tmp_path / "docs" / "data" / "serie.csv").exists() and (tmp_path / "docs" / ".nojekyll").exists()
    svg = (tmp_path / "docs" / "img" / "canasta_ru.svg").read_text(encoding="utf-8")
    assert svg.startswith("<svg") and "xmlns" in svg


def test_line_chart_handles_flat_and_single_series():
    flat = line_chart([{"name": "a", "color": "#000", "points": [("2026-01-01", 5.0), ("2026-01-08", 5.0)]}], label="x")
    assert "<path" in flat and "nan" not in flat.lower()
