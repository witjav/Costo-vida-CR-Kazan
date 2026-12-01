"""
Scraper EXPERIMENTAL de MegaMarket (megamarket.ru).

⚠️  Estado: NO verificado. Al 2026-10-18 megamarket.ru bloquea por completo las
    conexiones desde IPs fuera de Rusia ("запросы с вашего устройства похожи на
    автоматические"), incluso desde un navegador normal. Por eso el proyecto usa
    Magnit como tienda principal de Kazán.

Si tienes una IP rusa (VPN/proxy en Rusia), este módulo intenta:
  1. Abrir un navegador real (Playwright, perfil persistente en .mm_profile/).
  2. La primera vez (headless=False) debes elegir manualmente la dirección de
     entrega en Kazán y cerrar el aviso de cookies; el perfil lo recuerda.
  3. Navegar a /catalog/?q=<término> e interceptar las respuestas JSON de la API
     interna de búsqueda (`catalogService/catalog/search`), extrayendo nombre y
     precio de forma defensiva (la estructura puede cambiar).

Uso:
    python main.py scrape --stores megamarket --headful
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from .base import Candidate, Scraper

BASE_URL = "https://megamarket.ru"


def _first(d: dict, *keys, default=None):
    for k in keys:
        cur = d
        ok = True
        for part in k.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                ok = False
                break
        if ok and cur not in (None, ""):
            return cur
    return default


class MegaMarketScraper(Scraper):
    store = "megamarket"
    currency = "RUB"
    country = "Rusia (Kazán)"
    fields = ["name", "price", "old_price", "slug"]
    delay_s = 2.0

    def __init__(self, headless: bool = True, profile_dir: str | Path = ".mm_profile", proxy: str | None = None):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        kwargs = {"headless": headless, "locale": "ru-RU"}
        if proxy:
            kwargs["proxy"] = {"server": proxy}
        self._ctx = self._pw.chromium.launch_persistent_context(str(profile_dir), **kwargs)
        self._page = self._ctx.new_page()
        self._page.goto(BASE_URL, wait_until="domcontentloaded")
        if "автоматические" in self._page.content():
            raise RuntimeError("MegaMarket bloqueó la conexión (se requiere IP rusa).")
        if not headless:
            input(">> Selecciona tu dirección en Kazán en la ventana del navegador y presiona Enter aquí...")

    def metadata(self) -> dict:
        return {"source": BASE_URL, "experimental": True}

    def search_raw(self, term: str) -> list[list]:
        captured: list[dict] = []

        def on_response(resp):
            if "catalog/search" in resp.url and resp.request.method == "POST":
                try:
                    captured.append(resp.json())
                except Exception:  # noqa: BLE001
                    pass

        self._page.on("response", on_response)
        self._page.goto(f"{BASE_URL}/catalog/?q={quote(term)}", wait_until="networkidle")
        self._page.remove_listener("response", on_response)

        rows: list[list] = []
        for payload in captured:
            for it in payload.get("items", []) or []:
                goods = it.get("goods") or {}
                name = _first(goods, "title", "name") or _first(it, "title", "name")
                price = _first(it, "finalPrice", "price", "prices.finalPrice")
                if not name or not price:
                    continue
                old = _first(it, "crossedPrice", "oldPrice")
                slug = _first(goods, "webUrl", "goodsId", default="") or ""
                rows.append([" ".join(str(name).split()), float(price), float(old) if old else None, str(slug)])
        return rows

    @staticmethod
    def to_candidate(rec: dict) -> Candidate:
        slug = rec.get("slug") or ""
        url = slug if str(slug).startswith("http") else (f"{BASE_URL}/catalog/details/{slug}" if slug else "")
        price = float(rec["price"])
        return Candidate(name=rec["name"], price=price,
                         regular_price=float(rec["old_price"]) if rec.get("old_price") else price, url=url)

    def close(self):
        self._ctx.close()
        self._pw.stop()
