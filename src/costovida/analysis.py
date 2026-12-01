"""Construye las tablas comparativas en USD a partir de los snapshots."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .basket import BASKET, BasketItem
from .matcher import MatchResult, match_item
from .scrapers import get_scraper_class
from .scrapers.base import iter_records, load_snapshot


@dataclass
class StoreData:
    key: str            # "cr" | "ru"
    snapshot: dict
    path: Path

    @property
    def store(self) -> str:
        return self.snapshot["store"]

    @property
    def currency(self) -> str:
        return self.snapshot["currency"]


def load_store(key: str, path: Path) -> StoreData:
    return StoreData(key=key, snapshot=load_snapshot(path), path=Path(path))


def match_store(sd: StoreData, basket: list[BasketItem] = BASKET) -> dict[str, MatchResult]:
    cls = get_scraper_class(sd.store)
    by_item: dict[str, list] = {}
    for item_id, rec in iter_records(sd.snapshot):
        by_item.setdefault(item_id, []).append(cls.to_candidate(rec))
    out = {}
    for item in basket:
        query = item.cr if sd.key == "cr" else item.ru
        out[item.id] = match_item(item, sd.store, query, by_item.get(item.id, []))
    return out


def build_tables(cr: StoreData, ru: StoreData, fx: dict, price_mode: str = "actual",
                 basket: list[BasketItem] = BASKET) -> dict[str, pd.DataFrame]:
    """
    price_mode: "actual" (precio que se paga hoy, con promociones) o
                "regular" (precio sin promoción).
    """
    rates = fx["rates"]
    m_cr, m_ru = match_store(cr, basket), match_store(ru, basket)
    use_reg = price_mode == "regular"

    rows, detail = [], []
    for item in basket:
        row = {
            "id": item.id, "producto": item.nombre, "categoria": item.categoria,
            "unidad": item.unidad_base, "cantidad_mes": item.cantidad_mes,
        }
        for key, sd, matches in (("cr", cr, m_cr), ("ru", ru, m_ru)):
            res = matches[item.id]
            cur = sd.currency
            valid = res.valid
            if use_reg and valid:
                best = min(valid, key=lambda p: p.unit_price_regular)
                unit_local = best.unit_price_regular
                med_local = pd.Series([p.unit_price_regular for p in valid]).median()
                pack_local = best.candidate.regular_price or best.candidate.price
            elif valid:
                best = res.best
                unit_local = best.unit_price
                med_local = res.median_unit_price
                pack_local = best.candidate.price
            else:
                best = None
            row.update({
                f"{key}_producto": best.candidate.name if best else None,
                f"{key}_precio_empaque_{cur}": round(pack_local, 2) if best else None,
                f"{key}_cantidad_empaque": round(best.qty, 4) if best else None,
                f"{key}_precio_unit_{cur}": round(unit_local, 2) if best else None,
                f"{key}_precio_unit_usd": round(unit_local / rates[cur], 4) if best else None,
                f"{key}_mediana_unit_usd": round(med_local / rates[cur], 4) if best else None,
                f"{key}_n_validos": len(valid),
                f"{key}_url": best.candidate.url if best else None,
            })
            for p in valid + res.outliers:
                up = p.unit_price_regular if use_reg else p.unit_price
                detail.append({
                    "tienda": sd.store, "pais": key.upper(), "id": item.id, "producto_canasta": item.nombre,
                    "categoria": item.categoria, "unidad": item.unidad_base,
                    "nombre_tienda": p.candidate.name, "moneda": cur,
                    "precio_empaque": p.candidate.price, "precio_regular": p.candidate.regular_price,
                    "cantidad_empaque": round(p.qty, 4), "precio_unit_local": round(up, 2),
                    "precio_unit_usd": round(up / rates[cur], 4),
                    "elegido": best is not None and p is best, "atipico": p in res.outliers,
                    "url": p.candidate.url,
                })
        if row["cr_precio_unit_usd"] and row["ru_precio_unit_usd"]:
            row["ratio_kazan_vs_cr"] = round(row["ru_precio_unit_usd"] / row["cr_precio_unit_usd"], 3)
            row["dif_pct_kazan_vs_cr"] = round((row["ratio_kazan_vs_cr"] - 1) * 100, 1)
        else:
            row["ratio_kazan_vs_cr"] = None
            row["dif_pct_kazan_vs_cr"] = None
        for key in ("cr", "ru"):
            u = row[f"{key}_precio_unit_usd"]
            md = row[f"{key}_mediana_unit_usd"]
            row[f"{key}_costo_mes_usd"] = round(u * item.cantidad_mes, 2) if u else None
            row[f"{key}_costo_mes_tipico_usd"] = round(md * item.cantidad_mes, 2) if md else None
        rows.append(row)

    comp = pd.DataFrame(rows)
    det = pd.DataFrame(detail)
    both = comp.dropna(subset=["cr_precio_unit_usd", "ru_precio_unit_usd"])

    cat = (both.groupby("categoria", sort=False)
           .agg(productos=("id", "count"),
                cr_usd=("cr_costo_mes_usd", "sum"), ru_usd=("ru_costo_mes_usd", "sum"),
                cr_tipico_usd=("cr_costo_mes_tipico_usd", "sum"), ru_tipico_usd=("ru_costo_mes_tipico_usd", "sum"))
           .reset_index())
    total = pd.DataFrame([{
        "categoria": "TOTAL", "productos": len(both),
        "cr_usd": both["cr_costo_mes_usd"].sum(), "ru_usd": both["ru_costo_mes_usd"].sum(),
        "cr_tipico_usd": both["cr_costo_mes_tipico_usd"].sum(), "ru_tipico_usd": both["ru_costo_mes_tipico_usd"].sum(),
    }])
    summary = pd.concat([cat, total], ignore_index=True)
    summary["dif_pct"] = ((summary["ru_usd"] / summary["cr_usd"] - 1) * 100).round(1)
    summary["dif_pct_tipico"] = ((summary["ru_tipico_usd"] / summary["cr_tipico_usd"] - 1) * 100).round(1)
    for c in ("cr_usd", "ru_usd", "cr_tipico_usd", "ru_tipico_usd"):
        summary[c] = summary[c].round(2)

    meta = pd.DataFrame([
        {"clave": "tienda_cr", "valor": cr.store}, {"clave": "snapshot_cr", "valor": cr.path.name},
        {"clave": "fecha_cr", "valor": cr.snapshot.get("fetched_at")},
        {"clave": "tienda_ru", "valor": ru.store}, {"clave": "snapshot_ru", "valor": ru.path.name},
        {"clave": "fecha_ru", "valor": ru.snapshot.get("fetched_at")},
        {"clave": "tienda_ru_direccion", "valor": ru.snapshot.get("store_address", "")},
        {"clave": "usd_crc", "valor": rates["CRC"]}, {"clave": "usd_rub", "valor": rates["RUB"]},
        {"clave": "fx_fuente", "valor": fx.get("source", "")}, {"clave": "fx_fecha", "valor": fx.get("fetched_at", "")},
        {"clave": "modo_precio", "valor": price_mode},
        {"clave": "productos_comparables", "valor": len(both)},
        {"clave": "productos_sin_dato", "valor": ", ".join(comp.loc[~comp.index.isin(both.index), "producto"])},
    ])
    return {"comparacion": comp, "resumen": summary, "detalle": det, "meta": meta}
