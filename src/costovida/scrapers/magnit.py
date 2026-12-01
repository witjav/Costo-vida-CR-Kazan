"""
Scraper de Magnit (magnit.ru) para una tienda concreta de Kazán.

Endpoints (verificados el 2026-10-18 desde Costa Rica, sin VPN):
    GET  https://magnit.ru/webgate/shops/v1/shop_by_point?x=<lat>&y=<lon>
         -> tiendas cercanas a un punto (x = latitud, y = longitud)
    POST https://magnit.ru/webgate/v2/goods/search
         body: {"term": "...", "storeCode": "161927", "storeType": "1",
                "catalogType": "1", "pagination": {"limit": 50, "offset": 0}, ...}

Precios: vienen en kopeks (÷100). Para productos por peso (`weighted.isWeighted`)
`unitPrice` es el precio por kg y `price` corresponde a `shelfWeight` gramos.
`promotion.oldPrice` es el precio antes de la promoción (muchas promos son
"По карте": requieren la tarjeta de fidelidad de Magnit).

Si la petición directa con `requests` fuera bloqueada por el antifraude, el
scraper puede usar Playwright (navegador real) con `use_browser=True`.
"""
from __future__ import annotations

import json

import requests

from .base import DEFAULT_HEADERS, Candidate, Scraper

BASE_URL = "https://magnit.ru"
SEARCH_URL = f"{BASE_URL}/webgate/v2/goods/search"
SHOPS_URL = f"{BASE_URL}/webgate/shops/v1/shop_by_point"

# Centro de Kazán y tienda por defecto (ул. Карима Тинчурина, 9)
KAZAN_LAT, KAZAN_LON = 55.7963, 49.1088
DEFAULT_STORE_CODE = "161927"


class MagnitScraper(Scraper):
    store = "magnit"
    currency = "RUB"
    country = "Rusia (Kazán)"
    fields = ["name", "price", "old_price", "is_weighted", "unit_price_kg", "shelf_weight_g", "slug"]

    def __init__(self, store_code: str | None = None, store_type: str = "1", catalog_type: str = "1",
                 pages: int = 2, page_size: int = 50, timeout: int = 30, use_browser: bool = False):
        self.store_type = store_type
        self.catalog_type = catalog_type
        self.pages = pages
        self.page_size = page_size
        self.timeout = timeout
        self.use_browser = use_browser
        self.session = requests.Session()
        self.session.headers.update({**DEFAULT_HEADERS, "Origin": BASE_URL, "Referer": f"{BASE_URL}/search"})
        self._browser = None
        self.store_code = store_code or DEFAULT_STORE_CODE
        self.store_address = ""

    # ------------------------------------------------------------------ tiendas
    def find_store(self, lat: float = KAZAN_LAT, lon: float = KAZAN_LON) -> dict | None:
        """Busca la tienda Magnit más cercana a (lat, lon) y la selecciona."""
        resp = self.session.get(SHOPS_URL, params={"x": lat, "y": lon}, timeout=self.timeout)
        resp.raise_for_status()
        shops = [s for s in resp.json().get("shops", []) if s.get("active") and s.get("store_type") == 1]
        if not shops:
            return None
        shop = shops[0]
        self.store_code = str(shop["xml_id"])
        self.store_address = shop.get("formatted_address", "")
        return shop

    def metadata(self) -> dict:
        return {"source": SEARCH_URL, "store_code": self.store_code, "store_address": self.store_address}

    # ------------------------------------------------------------------ búsqueda
    def _body(self, term: str, offset: int) -> dict:
        return {
            "sort": {"order": "desc", "type": "popularity"},
            "pagination": {"limit": self.page_size, "offset": offset},
            "categories": [],
            "includeAdultGoods": True,
            "storeCode": self.store_code,
            "storeType": self.store_type,
            "catalogType": self.catalog_type,
            "term": term,
        }

    def _post(self, body: dict) -> dict:
        if self.use_browser:
            return self._post_browser(body)
        resp = self.session.post(SEARCH_URL, json=body, timeout=self.timeout)
        if resp.status_code in (401, 403, 429):
            # antifraude: reintentar con navegador real
            self.use_browser = True
            return self._post_browser(body)
        resp.raise_for_status()
        return resp.json()

    def _post_browser(self, body: dict) -> dict:
        """Ejecuta el fetch dentro de una página real de magnit.ru (Playwright)."""
        if self._browser is None:
            from playwright.sync_api import sync_playwright  # import perezoso
            self._pw = sync_playwright().start()
            self._browser = self._pw.chromium.launch(headless=True)
            self._page = self._browser.new_page(locale="ru-RU")
            self._page.goto(f"{BASE_URL}/search?term=%D1%80%D0%B8%D1%81", wait_until="domcontentloaded")
        js = """async (body) => {
            const r = await fetch('/webgate/v2/goods/search', {method: 'POST',
                headers: {'content-type': 'application/json'}, body: JSON.stringify(body)});
            return await r.text();
        }"""
        return json.loads(self._page.evaluate(js, body))

    def close(self):
        if self._browser is not None:
            self._browser.close()
            self._pw.stop()
            self._browser = None

    def search_raw(self, term: str) -> list[list]:
        rows: list[list] = []
        for page in range(self.pages):
            data = self._post(self._body(term, page * self.page_size))
            items = data.get("items") or []
            for it in items:
                w = it.get("weighted") or {}
                promo = it.get("promotion") or {}
                rows.append([
                    " ".join((it.get("name") or "").split()),
                    it["price"] / 100,
                    (promo.get("oldPrice") / 100) if promo.get("oldPrice") else None,
                    1 if w.get("isWeighted") else 0,
                    (w.get("unitPrice") / 100) if w.get("unitPrice") else None,
                    w.get("shelfWeight"),
                    f"{it.get('productId')}-{it.get('seoCode') or ''}",
                ])
            if len(items) < self.page_size:
                break
        return rows

    @staticmethod
    def to_candidate(rec: dict) -> Candidate:
        price = float(rec["price"])
        old = rec.get("old_price")
        regular = float(old) if old else price
        qty_override: dict[str, float] = {}
        if rec.get("is_weighted") and rec.get("unit_price_kg"):
            # normalizamos a "1 kg al precio por kg"
            ratio = regular / price if price else 1.0
            price = float(rec["unit_price_kg"])
            regular = round(price * ratio, 2)
            qty_override = {"kg": 1.0}
        product_id = str(rec.get("slug", "")).split("-")[0]
        return Candidate(
            name=rec["name"],
            price=round(price, 2),
            regular_price=round(regular, 2),
            url=f"{BASE_URL}/product/{product_id}" if product_id else "",
            qty_override=qty_override,
        )
