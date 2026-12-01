"""Registro de scrapers disponibles."""
from __future__ import annotations


def get_scraper_class(store: str):
    if store == "maxipali":
        from .maxipali import MaxiPaliScraper
        return MaxiPaliScraper
    if store == "magnit":
        from .magnit import MagnitScraper
        return MagnitScraper
    if store == "megamarket":
        from .megamarket import MegaMarketScraper
        return MegaMarketScraper
    raise ValueError(f"Tienda desconocida: {store}")


STORES = {
    "maxipali": {"pais": "cr", "moneda": "CRC", "nombre": "MaxiPalí (Costa Rica)"},
    "magnit": {"pais": "ru", "moneda": "RUB", "nombre": "Magnit (Kazán)"},
    "megamarket": {"pais": "ru", "moneda": "RUB", "nombre": "MegaMarket (Kazán) — experimental"},
}
