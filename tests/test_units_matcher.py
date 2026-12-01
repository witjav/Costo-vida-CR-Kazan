import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest  # noqa: E402

from costovida.basket import BASKET_BY_ID  # noqa: E402
from costovida.matcher import match_item, package_qty  # noqa: E402
from costovida.scrapers.magnit import MagnitScraper  # noqa: E402
from costovida.scrapers.maxipali import MaxiPaliScraper  # noqa: E402
from costovida.units import normalize, parse_measures, parse_size  # noqa: E402


@pytest.mark.parametrize("name,expected", [
    ("Arroz Indiana 99.9 4000 g", (4.0, "kg")),
    ("Arroz Tío Pelón Bio 95% grano entero - 1,8 kg", (1.8, "kg")),
    ("Aceite Mazola -946 ml", (0.946, "L")),
    ("Agua Alpina 12 Pack - 600 ml", (7.2, "L")),
    ("Atún Sardimar trocitos 4 Pack - 420 g", (0.42, "kg")),
    ("Pasta Dental Colgate Triple Acción 2 pack - 280 ml", (0.28, "L")),
    ("Jabón Protex Avena - 75 g 3 Pack", (0.225, "kg")),
    ("Papel Higiénico Nevax Extramás -  8 rollos", (8.0, "unidad")),
    ("Молоко Простоквашино 3,2% 930мл", (0.93, "L")),
    ("Яйцо куриное С0 10шт", (10.0, "unidad")),
    ("Йогурт Чудо 4шт х 100г", (0.4, "kg")),
    ("Сыр Моцарелла 45% вес с заливкой 250г вес сыра без заливки 100г", (0.1, "kg")),
])
def test_parse_size(name, expected):
    assert parse_size(name) == pytest.approx(expected) if isinstance(expected[0], float) else parse_size(name) == expected


def test_parse_measures_eggs_and_bare_kg():
    assert parse_measures("Huevo Gallina Por Kilo Cartón de 30 Uds") == {"kg": 1.0, "unidad": 30.0}
    assert parse_measures("Banano Datil Empacado Kg - 12 A 15 Unidades Por Kg. Aproximadamente") == {"kg": 1.0}


def test_normalize_keeps_cyrillic_short_i():
    assert normalize("Йогурт  Ёжик") == "йогурт ежик"
    assert normalize("Azúcar Doña María") == "azucar dona maria"


def test_maxipali_kg_product_price_per_kilo():
    c = MaxiPaliScraper.to_candidate({"name": "Huevo Gallina Precio Indicado Por Kilo Cartón de 30 Uds",
                                      "price": 1500, "list_price": 1500, "measurement_unit": "kg",
                                      "unit_multiplier": 1.91, "slug": "x"})
    assert c.price == pytest.approx(2865)
    assert package_qty(c, BASKET_BY_ID["huevos"]) == 30


def test_magnit_weighted_normalized_to_kg():
    c = MagnitScraper.to_candidate({"name": "Бананы", "price": 209.98, "old_price": None, "is_weighted": 1,
                                    "unit_price_kg": 149.99, "shelf_weight_g": 1400, "slug": "3412090001-banany"})
    assert c.price == 149.99 and c.qty_override == {"kg": 1.0}
    assert c.url == "https://magnit.ru/product/3412090001"


def test_match_filters_and_picks_cheapest():
    item = BASKET_BY_ID["arroz"]
    cands = [MaxiPaliScraper.to_candidate(r) for r in [
        {"name": "Arroz Indiana 80% grano entero - 1800 g", "price": 900, "list_price": 900, "measurement_unit": "un", "unit_multiplier": 1, "slug": "a"},
        {"name": "Arroz integral Tío Pelón - 1800 g", "price": 500, "list_price": 500, "measurement_unit": "un", "unit_multiplier": 1, "slug": "b"},
        {"name": "Arroz Sabemas 99% - 4000 g", "price": 2000, "list_price": 2400, "measurement_unit": "un", "unit_multiplier": 1, "slug": "c"},
    ]]
    res = match_item(item, "maxipali", item.cr, cands)
    assert len(res.valid) == 2                       # el integral queda excluido
    assert res.best.candidate.name.startswith("Arroz Indiana")
    assert res.best.unit_price == pytest.approx(500)
