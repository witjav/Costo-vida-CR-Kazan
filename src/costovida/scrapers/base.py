"""Tipos comunes y utilidades para los scrapers."""
from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/141.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-CR,es;q=0.9,ru;q=0.8,en;q=0.7",
}


@dataclass
class Candidate:
    """Un producto devuelto por la tienda, ya normalizado."""
    name: str
    price: float                       # precio que se paga hoy por el empaque (moneda local)
    regular_price: float | None        # precio sin promoción (si la tienda lo indica)
    url: str = ""
    category: str = ""
    # cantidades conocidas por metadatos de la tienda (p.ej. productos por peso):
    # {"kg": 1.0} significa que `price` corresponde a 1 kg.
    qty_override: dict[str, float] = field(default_factory=dict)
    raw: list | None = None            # fila original (para depurar / guardar)


class Scraper(ABC):
    """Interfaz mínima: buscar un término y devolver candidatos."""

    store: str = ""
    currency: str = ""
    country: str = ""
    fields: list[str] = []
    delay_s: float = 0.6  # pausa cortés entre peticiones

    @abstractmethod
    def search_raw(self, term: str) -> list[list]:
        """Devuelve filas crudas (listas alineadas con `fields`)."""

    @staticmethod
    @abstractmethod
    def to_candidate(rec: dict) -> Candidate:
        """Convierte una fila cruda (como dict campo->valor) en Candidate."""

    def metadata(self) -> dict:
        return {}

    # ------------------------------------------------------------------
    def collect(self, queries: Iterable[tuple[str, str]], log=print) -> dict:
        """
        queries: iterable de (item_id, término[;término2...]).
        Devuelve un dict serializable con todas las filas crudas por producto.
        """
        items: dict[str, list[list]] = {}
        for item_id, terms in queries:
            rows: list[list] = []
            seen: set[str] = set()
            for term in [t.strip() for t in terms.split(";") if t.strip()]:
                try:
                    found = self.search_raw(term)
                except Exception as exc:  # noqa: BLE001 - seguimos con el resto
                    log(f"  ! {self.store}: error buscando '{term}': {exc}")
                    found = []
                for r in found:
                    key = r[-1] if r else None
                    if key in seen:
                        continue
                    seen.add(key)
                    rows.append(r)
                time.sleep(self.delay_s)
            items[item_id] = rows
            log(f"  {self.store:<10} {item_id:<16} {len(rows):>4} resultados")
        return {
            "store": self.store,
            "country": self.country,
            "currency": self.currency,
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **self.metadata(),
            "fields": self.fields,
            "items": items,
        }


# ---------------------------------------------------------------------- I/O

def save_snapshot(data: dict, raw_dir: Path) -> Path:
    raw_dir.mkdir(parents=True, exist_ok=True)
    day = data["fetched_at"][:10]
    path = raw_dir / f"{data['store']}_{day}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load_snapshot(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def iter_records(snapshot: dict):
    """Itera (item_id, dict) a partir de un snapshot compacto (fields + filas)."""
    fields = snapshot["fields"]
    for item_id, rows in snapshot["items"].items():
        for row in rows:
            yield item_id, dict(zip(fields, row))


def latest_snapshot(raw_dir: Path, prefix: str) -> Path | None:
    files = sorted(Path(raw_dir).glob(f"{prefix}_*.json"))
    return files[-1] if files else None
