"""
Historial de ejecuciones.

Cada corrida (`python main.py update`) agrega filas a tres CSV pequeños en
`data/history/`, que se versionan en git y alimentan el panel:

  serie.csv       1 fila por (fecha, modo): totales de la canasta, tipo de cambio, metadatos
  categorias.csv  1 fila por (fecha, modo, categoría)
  productos.csv   1 fila por (fecha, modo, producto): precio unitario local y en USD

Ejecutar dos veces el mismo día reemplaza esa fecha (no duplica).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

SERIE = "serie.csv"
CATEGORIAS = "categorias.csv"
PRODUCTOS = "productos.csv"

_PROD_COLS = {
    "id": "id", "categoria": "categoria", "unidad": "unidad", "cantidad_mes": "cantidad_mes",
    "cr_producto": "cr_producto", "ru_producto": "ru_producto",
    "cr_precio_unit_CRC": "cr_precio_unit_crc", "cr_precio_unit_usd": "cr_precio_unit_usd",
    "ru_precio_unit_RUB": "ru_precio_unit_rub", "ru_precio_unit_usd": "ru_precio_unit_usd",
    "cr_mediana_unit_usd": "cr_mediana_unit_usd", "ru_mediana_unit_usd": "ru_mediana_unit_usd",
}


def _replace_run(path: Path, new: pd.DataFrame, date: str, mode: str) -> None:
    """Reemplaza las filas de (fecha, modo) y deja el archivo ordenado por fecha."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = pd.read_csv(path, encoding="utf-8-sig", dtype={"fecha": str})
        old = old[~((old["fecha"] == date) & (old["modo"] == mode))]
        new = pd.concat([old, new], ignore_index=True) if len(old) else new
    new = new.sort_values(["fecha", "modo"], kind="stable")
    new.to_csv(path, index=False, encoding="utf-8-sig")


def record_run(tables: dict[str, pd.DataFrame], cr, ru, fx: dict, mode: str,
               history_dir: Path, run_date: str | None = None) -> str:
    """Guarda una corrida en el historial. Devuelve la fecha usada (YYYY-MM-DD)."""
    comp, resumen = tables["comparacion"], tables["resumen"]
    both = comp.dropna(subset=["cr_precio_unit_usd", "ru_precio_unit_usd"])
    total = resumen[resumen["categoria"] == "TOTAL"].iloc[0]
    date = run_date or str(cr.snapshot["fetched_at"])[:10]
    rates = fx["rates"]

    serie = pd.DataFrame([{
        "fecha": date, "modo": mode, "productos": int(total["productos"]),
        "cr_usd": total["cr_usd"], "ru_usd": total["ru_usd"],
        "cr_tipico_usd": total["cr_tipico_usd"], "ru_tipico_usd": total["ru_tipico_usd"],
        "dif_pct": total["dif_pct"], "dif_pct_tipico": total["dif_pct_tipico"],
        "cr_total_crc": round(float((both["cr_precio_unit_CRC"] * both["cantidad_mes"]).sum()), 2),
        "ru_total_rub": round(float((both["ru_precio_unit_RUB"] * both["cantidad_mes"]).sum()), 2),
        "usd_crc": round(float(rates["CRC"]), 4), "usd_rub": round(float(rates["RUB"]), 4),
        "tienda_cr": cr.store, "tienda_ru": ru.store,
        "tienda_ru_codigo": ru.snapshot.get("store_code", ""),
        "direccion_ru": ru.snapshot.get("store_address", ""),
        "fecha_cr": cr.snapshot.get("fetched_at"), "fecha_ru": ru.snapshot.get("fetched_at"),
        "fecha_fx": fx.get("fetched_at"),
    }])
    _replace_run(history_dir / SERIE, serie, date, mode)

    cats = resumen[resumen["categoria"] != "TOTAL"][["categoria", "productos", "cr_usd", "ru_usd", "dif_pct"]].copy()
    cats.insert(0, "modo", mode)
    cats.insert(0, "fecha", date)
    _replace_run(history_dir / CATEGORIAS, cats, date, mode)

    prods = comp[list(_PROD_COLS)].rename(columns=_PROD_COLS).copy()
    prods.insert(0, "modo", mode)
    prods.insert(0, "fecha", date)
    _replace_run(history_dir / PRODUCTOS, prods, date, mode)
    return date


def load_history(history_dir: Path, mode: str = "actual") -> dict[str, pd.DataFrame]:
    out = {}
    for key, name in (("serie", SERIE), ("categorias", CATEGORIAS), ("productos", PRODUCTOS)):
        path = Path(history_dir) / name
        if not path.exists():
            raise FileNotFoundError(f"No hay historial ({name}). Ejecuta `python main.py update` o `import-history`.")
        df = pd.read_csv(path, encoding="utf-8-sig", dtype={"fecha": str})
        out[key] = df[df["modo"] == mode].sort_values("fecha", kind="stable").reset_index(drop=True)
    return out


# ---------------------------------------------------------------- control de calidad

def _parse(ts: str) -> datetime:
    dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def check_fresh(cr, ru, fx: dict, now: datetime | None = None,
                max_age_h: float = 48, max_gap_h: float = 36) -> list[str]:
    """
    Evita registrar en el historial datos mezclados o viejos (por ejemplo, precios nuevos de
    Costa Rica con un snapshot viejo de Kazán). Devuelve la lista de problemas (vacía = todo bien).
    """
    now = now or datetime.now(timezone.utc)
    stamps = {"MaxiPalí": _parse(cr.snapshot["fetched_at"]), "Kazán": _parse(ru.snapshot["fetched_at"]),
              "FX": _parse(fx["fetched_at"])}
    issues = [f"{name}: datos de hace {(now - ts).total_seconds() / 3600:.0f} h (máx. {max_age_h:.0f} h)"
              for name, ts in stamps.items() if now - ts > timedelta(hours=max_age_h)]
    gap = abs(stamps["MaxiPalí"] - stamps["Kazán"])
    if gap > timedelta(hours=max_gap_h):
        issues.append(f"Los snapshots de CR y Kazán están separados por {gap.total_seconds() / 3600:.0f} h "
                      f"(máx. {max_gap_h:.0f} h)")
    return issues


def coverage(snapshot: dict) -> float:
    """Fracción de productos de la canasta que devolvieron al menos un resultado."""
    items = snapshot.get("items", {})
    return sum(1 for rows in items.values() if rows) / len(items) if items else 0.0


# ---------------------------------------------------------------- importar snapshots existentes

def import_snapshots(raw_dir: Path, history_dir: Path, modes=("actual", "regular"),
                     ru_store: str = "magnit", log=print) -> list[str]:
    """
    Construye el historial a partir de pares (MaxiPalí, Magnit) con la MISMA fecha en data/raw/.
    Usa el tipo de cambio del mismo día (o el más cercano posterior). Es idempotente.
    """
    from .analysis import build_tables, load_store
    from .fx import load_rates

    raw_dir = Path(raw_dir)
    day = lambda p: p.stem.split("_")[-1]  # noqa: E731
    cr_files = {day(p): p for p in raw_dir.glob("maxipali_*.json")}
    ru_files = {day(p): p for p in raw_dir.glob(f"{ru_store}_*.json")}
    fx_days = sorted(day(p) for p in raw_dir.glob("fx_*.json"))
    done = []
    for d in sorted(set(cr_files) & set(ru_files)):
        fx_day = next((f for f in fx_days if f >= d), fx_days[-1] if fx_days else None)
        if fx_day is None:
            log(f"  ! {d}: no hay archivo de tipo de cambio, se omite")
            continue
        fx = load_rates(raw_dir, fx_day)
        cr, ru = load_store("cr", cr_files[d]), load_store("ru", ru_files[d])
        for mode in modes:
            record_run(build_tables(cr, ru, fx, price_mode=mode), cr, ru, fx, mode, history_dir, run_date=d)
        log(f"  {d}: importado (FX {fx_day})")
        done.append(d)
    return done
