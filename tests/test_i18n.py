import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from costovida.basket import BASKET, CATEGORIAS  # noqa: E402
from costovida.i18n import CATEGORIES, LANGS, PRODUCTS, T  # noqa: E402


def test_every_product_and_category_translated():
    assert {b.id for b in BASKET} <= set(PRODUCTS)
    assert set(CATEGORIAS) <= set(CATEGORIES)


def test_every_string_has_all_languages():
    for key, d in T.items():
        assert set(LANGS) <= set(d), key


def test_report_contains_three_languages():
    from costovida import config
    from costovida.analysis import build_tables, load_store
    from costovida.fx import load_rates
    from costovida.report import build_html
    raw = config.RAW_DIR
    tables = build_tables(load_store("cr", sorted(raw.glob("maxipali_*.json"))[-1]),
                          load_store("ru", sorted(raw.glob("magnit_*.json"))[-1]), load_rates(raw))
    html = build_html(tables)
    assert 'lang="es"' in html and 'lang="en"' in html and 'lang="ru"' in html
    assert "Стоимость жизни" in html and "Cost of living" in html and "Costo de vida" in html
    one = build_html(tables, langs=["en"], default="en")
    assert "Стоимость жизни" not in one and 'class="langs"' not in one
