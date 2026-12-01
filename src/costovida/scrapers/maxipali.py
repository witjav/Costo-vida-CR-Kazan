"""
Scraper de MaxiPalí (Walmart Costa Rica) usando la API pública de catálogo VTEX.

Endpoint:
    GET https://www.maxipali.co.cr/api/catalog_system/pub/products/search
        ?ft=<texto>&_from=0&_to=49

Notas sobre los precios (verificado el 2026-10-18):
  * `Price`      -> precio actual (con promoción si la hay)
  * `ListPrice`  -> precio regular
  * measurementUnit == "kg" -> el precio mostrado es POR KILO y `unitMultiplier`
    es el peso aproximado del empaque (p.ej. cartón de 30 huevos = 1.91 kg).
  * measurementUnit == "un" y unitMultiplier > 1 -> se vende en múltiplos
    (p.ej. cerveza x24): el precio es por unidad y el total = Price * unitMultiplier.
"""
from __future__ import annotations

import requests

from .base import DEFAULT_HEADERS, Candidate, Scraper

BASE_URL = "https://www.maxipali.co.cr"
SEARCH_URL = f"{BASE_URL}/api/catalog_system/pub/products/search"


class MaxiPaliScraper(Scraper):
    store = "maxipali"
    currency = "CRC"
    country = "Costa Rica"
    fields = ["name", "price", "list_price", "measurement_unit", "unit_multiplier", "category", "slug"]

    def __init__(self, pages: int = 2, page_size: int = 50, timeout: int = 30):
        self.pages = pages
        self.page_size = page_size          # VTEX permite como máximo 50 por página
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def metadata(self) -> dict:
        return {"source": SEARCH_URL}

    def search_raw(self, term: str) -> list[list]:
        rows: list[list] = []
        for page in range(self.pages):
            start = page * self.page_size
            params = {"ft": term, "_from": start, "_to": start + self.page_size - 1}
            resp = self.session.get(SEARCH_URL, params=params, timeout=self.timeout)
            if resp.status_code not in (200, 206):
                resp.raise_for_status()
            products = resp.json()
            if not products:
                break
            for p in products:
                try:
                    item = p["items"][0]
                    offer = item["sellers"][0]["commertialOffer"]
                except (KeyError, IndexError, TypeError):
                    continue
                if not offer.get("IsAvailable") or not offer.get("Price"):
                    continue
                rows.append([
                    " ".join(p.get("productName", "").split()),
                    float(offer["Price"]),
                    float(offer.get("ListPrice") or offer["Price"]),
                    item.get("measurementUnit", "un"),
                    float(item.get("unitMultiplier") or 1),
                    (p.get("categories") or [""])[0],
                    p.get("linkText", ""),
                ])
            if len(products) < self.page_size:
                break
        return rows

    @staticmethod
    def to_candidate(rec: dict) -> Candidate:
        price = float(rec["price"])
        regular = float(rec.get("list_price") or price)
        mu = (rec.get("measurement_unit") or "un").lower()
        um = float(rec.get("unit_multiplier") or 1)
        qty_override: dict[str, float] = {}
        if mu == "kg":
            # precio por kilo; empaque ≈ um kg
            qty_override = {"kg": um}
            price, regular = price * um, regular * um
        elif um > 1:
            price, regular = price * um, regular * um
        slug = rec.get("slug", "")
        return Candidate(
            name=rec["name"],
            price=round(price, 2),
            regular_price=round(regular, 2),
            url=f"{BASE_URL}/{slug}/p" if slug else "",
            category=rec.get("category", "") or "",
            qty_override=qty_override,
        )
