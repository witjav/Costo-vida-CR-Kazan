"""
Empareja los resultados de cada tienda con los productos de la canasta y
calcula el precio por unidad base (kg, L o unidad).

Estrategia por producto:
  1. Filtrar por regex include / exclude (y categoría en MaxiPalí).
  2. Determinar la cantidad del empaque en la unidad base:
       - metadatos de la tienda (productos por peso), o
       - tamaño extraído del nombre (units.parse_measures), o
       - conversión unidad<->kg con peso_unidad_kg.
  3. Precio por unidad base = precio / cantidad.
  4. Descartar valores atípicos (errores de nombre como "200L" en vez de "200ml"):
     precio unitario < 15 % de la mediana (solo si hay >= 4 candidatos).
  5. Elegir el candidato MÁS BARATO por unidad ("canasta económica") y guardar
     también la mediana de los candidatos válidos ("canasta típica").
"""
from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field

from .basket import BasketItem, StoreQuery
from .scrapers.base import Candidate
from .units import convert, normalize, parse_measures

OUTLIER_RATIO = 0.15
OUTLIER_MIN_N = 4


@dataclass
class Priced:
    candidate: Candidate
    qty: float               # cantidad del empaque en unidad_base
    unit_price: float        # precio por unidad_base (precio actual)
    unit_price_regular: float


@dataclass
class MatchResult:
    item: BasketItem
    store: str
    valid: list[Priced] = field(default_factory=list)
    rejected: int = 0
    outliers: list[Priced] = field(default_factory=list)

    @property
    def best(self) -> Priced | None:
        return min(self.valid, key=lambda p: p.unit_price) if self.valid else None

    @property
    def median_unit_price(self) -> float | None:
        return statistics.median(p.unit_price for p in self.valid) if self.valid else None


def _passes(cand: Candidate, q: StoreQuery) -> bool:
    name = normalize(cand.name)
    if q.include and not re.search(q.include, name):
        return False
    if q.exclude and re.search(q.exclude, name):
        return False
    if q.category and cand.category and not re.search(q.category, normalize(cand.category)):
        return False
    return True


def package_qty(cand: Candidate, item: BasketItem) -> float | None:
    measures = parse_measures(cand.name)
    measures.update(cand.qty_override)
    base = item.unidad_base

    if base == "unidad":
        if "unidad" in measures:
            return measures["unidad"]
        if "kg" in measures and item.peso_unidad_kg:
            return convert(measures["kg"], "kg", "unidad", item.peso_unidad_kg)
        # artículos que se venden de a uno (desodorante, champú…): 1 unidad
        return 1.0 if ("kg" in measures or "L" in measures) and not item.peso_unidad_kg else None

    if base in measures:
        return measures[base]
    other = "L" if base == "kg" else "kg"
    if other in measures:
        return convert(measures[other], other, base)          # densidad ≈ 1
    if base == "kg" and "unidad" in measures and item.peso_unidad_kg:
        return convert(measures["unidad"], "unidad", "kg", item.peso_unidad_kg)
    if base == "kg" and item.peso_unidad_kg and re.search(r"\bunidad\b|\bшт\b", normalize(cand.name)):
        return item.peso_unidad_kg                              # "Banano - Unidad"
    return None


def match_item(item: BasketItem, store: str, query: StoreQuery, candidates: list[Candidate]) -> MatchResult:
    res = MatchResult(item=item, store=store)
    priced: list[Priced] = []
    for c in candidates:
        if not _passes(c, query):
            res.rejected += 1
            continue
        qty = package_qty(c, item)
        if not qty or qty <= 0:
            res.rejected += 1
            continue
        reg = c.regular_price or c.price
        priced.append(Priced(c, qty, c.price / qty, reg / qty))

    if len(priced) >= OUTLIER_MIN_N:
        med = statistics.median(p.unit_price for p in priced)
        res.valid = [p for p in priced if p.unit_price >= OUTLIER_RATIO * med]
        res.outliers = [p for p in priced if p.unit_price < OUTLIER_RATIO * med]
    else:
        res.valid = priced
    return res
