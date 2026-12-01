"""
Normalización de nombres y extracción de tamaño/cantidad desde el nombre del producto.

Soporta español (MaxiPalí) y ruso (Magnit / MegaMarket):
    "Arroz Indiana 99.9 4000 g"            -> (4.0, "kg")
    "Aceite Clover De Soya - 3000ml"        -> (3.0, "L")
    "Atún Sardimar 4 Pack - 420 g"          -> (0.42, "kg")   (el total ya viene indicado)
    "Agua Alpina 12 Pack - 600 ml"          -> (7.2, "L")
    "Coca Cola 2 pack - 6000 ml"            -> (6.0, "L")
    "Papel Higiénico Nevax - 8 rollos"      -> (8, "unidad")
    "Молоко Простоквашино 3,2% 930мл"       -> (0.93, "L")
    "Яйцо куриное С0 10шт"                  -> (10, "unidad")
    "Йогурт 4шт х 100г"                     -> (0.4, "kg")
"""
from __future__ import annotations

import re
import unicodedata

# ----------------------------------------------------------------- normalize

def normalize(text: str) -> str:
    """minúsculas, sin tildes (ES), ё->е (RU), espacios colapsados."""
    if not text:
        return ""
    t = text.lower().replace("ё", "е")
    # quitar diacríticos latinos sin romper el cirílico (й se descompone en и + breve)
    t = unicodedata.normalize("NFD", t)
    t = "".join(ch for ch in t if not (unicodedata.combining(ch) and ch != "̆"))
    t = unicodedata.normalize("NFC", t)
    return re.sub(r"\s+", " ", t).strip()


# ----------------------------------------------------------------- parsing

_NUM = r"(\d+(?:[.,]\d+)?)"

# unidad -> (unidad_base, factor)
_UNITS: dict[str, tuple[str, float]] = {}
for _u in ("kg", "kgs", "kilo", "kilos", "kilogramo", "kilogramos", "кг"):
    _UNITS[_u] = ("kg", 1.0)
for _u in ("g", "gr", "grs", "gramo", "gramos", "г", "гр"):
    _UNITS[_u] = ("kg", 0.001)
for _u in ("l", "lt", "lts", "litro", "litros", "л"):
    _UNITS[_u] = ("L", 1.0)
for _u in ("ml", "mls", "мл"):
    _UNITS[_u] = ("L", 0.001)
for _u in ("oz",):
    _UNITS[_u] = ("kg", 0.0283495)
for _u in ("un", "und", "unid", "unidad", "unidades", "uds", "ud", "u", "pz", "piezas",
           "rollo", "rollos", "шт", "штук", "штуки", "рулон", "рулона", "рулонов", "пак", "пакетиков"):
    _UNITS[_u] = ("unidad", 1.0)

_UNIT_ALT = "|".join(sorted((re.escape(u) for u in _UNITS), key=len, reverse=True))
# número + unidad, la unidad no debe continuar con letra (evita "g" de "grasa")
_MEASURE_RE = re.compile(rf"{_NUM}\s*({_UNIT_ALT})(?![a-zа-я])")
# multiplicador explícito: "4 x 100 g", "6х355мл", "4шт х 100г", "4 pack x 100g"
_MULTI_RE = re.compile(
    rf"(\d+)\s*(?:шт|uds?|unid(?:ades)?|un|pack|pk|p)?\.?\s*[x×х\*]\s*{_NUM}\s*({_UNIT_ALT})(?![a-zа-я])"
)
_MULTI_RE_REV = re.compile(
    rf"{_NUM}\s*({_UNIT_ALT})\s*[x×х\*]\s*(\d+)\s*(?:шт|uds?|unid(?:ades)?|un)?(?![a-zа-я0-9])"
)
_PACK_RE = re.compile(r"(\d+)\s*-?\s*(?:pack|pk|pck|paquete)(?![a-z])|(?:pack|paquete)\s*(?:de\s*)?(\d+)")
_DRINK_RE = re.compile(r"agua|cola|gaseosa|refresco|cerveza|jugo|nectar|bebida|leche|soda|te frio|вода|пиво|сок|нектар|напиток|молоко")
_BARE_KG_RE = re.compile(r"(?:^|[\s\-(])(kg|kilo|кг)(?![a-zа-я])")


def _to_float(s: str) -> float:
    return float(s.replace(",", "."))


def parse_measures(name: str) -> dict[str, float]:
    """
    Extrae todas las medidas reconocibles del nombre.
    Devuelve un dict {unidad_base: cantidad}, p.ej. {"kg": 1.91, "unidad": 30}.
    """
    n = normalize(name)
    out: dict[str, float] = {}

    # 1) multiplicadores explícitos "4 x 100 g" / "100 g x 4"
    for rx, order in ((_MULTI_RE, "count_first"), (_MULTI_RE_REV, "qty_first")):
        m = rx.search(n)
        if not m:
            continue
        if order == "count_first":
            count, qty, unit = int(m.group(1)), _to_float(m.group(2)), m.group(3)
        else:
            qty, unit, count = _to_float(m.group(1)), m.group(2), int(m.group(3))
        base, f = _UNITS[unit]
        if base != "unidad" and 1 < count <= 100:
            out[base] = round(count * qty * f, 6)
            out["unidad"] = float(count)
            return out

    measures = [(_to_float(q), u) for q, u in _MEASURE_RE.findall(n)]
    weight_vol = [(q * _UNITS[u][1], _UNITS[u][0]) for q, u in measures if _UNITS[u][0] != "unidad" and q > 0]
    counts = [q for q, u in measures if _UNITS[u][0] == "unidad" and q > 0]
    pm = _PACK_RE.search(n)
    packs = int(pm.group(1) or pm.group(2)) if pm else 0

    if weight_vol:
        # si hay varias medidas, la última suele ser el contenido neto
        qty, base = weight_vol[-1]
        # MaxiPalí a veces indica el total ("Atún 3 Pack - 420 g", "Pasta dental
        # 2 pack - 280 ml") y a veces la unidad ("Agua 12 Pack - 600 ml").
        # Heurística: en bebidas <= 1 L y en sólidos < 200 g la cifra suele ser
        # por unidad -> multiplicar.
        is_drink = bool(_DRINK_RE.search(n))
        if 1 < packs <= 48 and ((base == "L" and is_drink and qty <= 1.0) or (base == "kg" and qty < 0.2)):
            qty *= packs
        out[base] = round(qty, 6)
    elif _BARE_KG_RE.search(n):      # "Banano Datil Empacado Kg - 12 a 15 unidades por kg"
        out["kg"] = 1.0

    if counts and not re.search(r"aproximad", n):
        out["unidad"] = float(max(counts))
    elif counts and "kg" not in out:
        out["unidad"] = float(max(counts))
    elif 1 < packs <= 48:
        out.setdefault("unidad", float(packs))
    return out


def parse_size(name: str) -> tuple[float, str] | None:
    """Medida principal: peso/volumen si existe, si no conteo de unidades."""
    m = parse_measures(name)
    for base in ("kg", "L", "unidad"):
        if base in m:
            return m[base], base
    return None


def convert(qty: float, unit: str, target: str, peso_unidad_kg: float | None = None) -> float | None:
    """Convierte una cantidad a la unidad objetivo. kg<->L asume densidad 1."""
    if unit == target:
        return qty
    if {unit, target} == {"kg", "L"}:
        return qty  # densidad ≈ 1 (pasta dental, yogur, jabón líquido…)
    if peso_unidad_kg:
        if unit == "unidad" and target == "kg":
            return qty * peso_unidad_kg
        if unit == "kg" and target == "unidad":
            return qty / peso_unidad_kg
    return None
