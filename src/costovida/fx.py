"""
Tipos de cambio: cuántas unidades de moneda local equivalen a 1 USD.

Fuentes (en orden):
  1. open.er-api.com (gratuita, sin API key; incluye CRC y RUB)
  2. Banco Central de Rusia vía cbr-xml-daily.ru (solo RUB)
  3. Valores manuales en config (FX_FALLBACK)

Cada consulta se guarda en data/raw/fx_YYYY-MM-DD.json para que el análisis
sea reproducible con la misma tasa del día del scraping.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

ER_API = "https://open.er-api.com/v6/latest/USD"
CBR_API = "https://www.cbr-xml-daily.ru/daily_json.js"


def fetch_rates(currencies=("CRC", "RUB"), fallback: dict | None = None, timeout: int = 20) -> dict:
    rates: dict[str, float] = {}
    meta: dict = {"base": "USD", "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        j = requests.get(ER_API, timeout=timeout).json()
        if j.get("result") == "success":
            rates.update({c: float(j["rates"][c]) for c in currencies if c in j["rates"]})
            meta["source"] = ER_API
            meta["source_updated"] = j.get("time_last_update_utc")
    except Exception as exc:  # noqa: BLE001
        meta["er_api_error"] = str(exc)

    try:  # verificación cruzada / respaldo para RUB
        j = requests.get(CBR_API, timeout=timeout).json()
        cbr = float(j["Valute"]["USD"]["Value"]) / float(j["Valute"]["USD"].get("Nominal", 1))
        meta["cross_check"] = {"RUB_cbr": cbr, "cbr_date": j.get("Date", "")[:10], "cbr_source": CBR_API}
        rates.setdefault("RUB", cbr)
    except Exception as exc:  # noqa: BLE001
        meta["cbr_error"] = str(exc)

    for c in currencies:
        if c not in rates and fallback and c in fallback:
            rates[c] = float(fallback[c])
            meta.setdefault("fallback_used", []).append(c)
    missing = [c for c in currencies if c not in rates]
    if missing:
        raise RuntimeError(f"No se pudo obtener tipo de cambio para: {missing}")
    meta["rates"] = rates
    return meta


def save_rates(meta: dict, raw_dir: Path) -> Path:
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / f"fx_{meta['fetched_at'][:10]}.json"
    path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_rates(raw_dir: Path, date: str | None = None) -> dict:
    files = sorted(Path(raw_dir).glob("fx_*.json"))
    if date:
        files = [f for f in files if date in f.name] or files
    if not files:
        raise FileNotFoundError("No hay archivos fx_*.json; ejecuta `python main.py fx`.")
    return json.loads(files[-1].read_text(encoding="utf-8"))


def to_usd(amount: float, currency: str, rates: dict) -> float:
    return amount / rates[currency]
