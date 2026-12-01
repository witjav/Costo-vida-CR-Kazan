#!/usr/bin/env python
"""
Costo de vida: Costa Rica (MaxiPalí) vs Kazán (Magnit / MegaMarket).

Uso rápido:
    python main.py all                  # scrape + tipo de cambio + análisis + reporte
    python main.py scrape               # solo descarga precios (MaxiPalí y Magnit)
    python main.py fx                   # solo tipo de cambio del día
    python main.py analyze              # análisis con los snapshots más recientes
    python main.py analyze --precio regular
    python main.py analyze --lang en              # reporte trilingüe (ES/EN/RU) que abre en inglés
    python main.py analyze --split-langs          # además, un HTML por idioma
    python main.py analyze --cr data/raw/maxipali_2026-10-18.json --ru data/raw/magnit_2026-10-18.json
    python main.py scrape --stores megamarket --headful   # experimental, requiere IP rusa

Automatización y panel (ver README, sección «Automatización»):
    python main.py update               # scrape + fx + análisis + historial + panel (docs/)
    python main.py import-history       # crea el historial a partir de los snapshots de data/raw/
    python main.py dashboard            # regenera docs/ desde data/history/ (sin descargar nada)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from costovida import config  # noqa: E402
from costovida.basket import BASKET  # noqa: E402
from costovida.scrapers import STORES, get_scraper_class  # noqa: E402
from costovida.scrapers.base import latest_snapshot, save_snapshot  # noqa: E402


def _rel(path: Path) -> Path:
    try:
        return Path(path).relative_to(ROOT)
    except ValueError:
        return Path(path)


def _scrape_store(store: str, args) -> dict:
    """Descarga una tienda y devuelve el snapshot (sin guardarlo)."""
    cls = get_scraper_class(store)
    side = STORES[store]["pais"]
    queries = [(b.id, (b.cr if side == "cr" else b.ru).term) for b in BASKET]
    if args.only:
        queries = [q for q in queries if q[0] in args.only]
    print(f"\n== {STORES[store]['nombre']} ({len(queries)} productos) ==")
    if store == "magnit":
        scraper = cls(store_code=args.magnit_store, use_browser=args.browser)
        if not args.magnit_store:
            try:
                shop = scraper.find_store(*config.KAZAN_COORDS)
                if shop:
                    print(f"  Tienda: {shop['xml_id']} · {shop.get('formatted_address','')}")
            except Exception as exc:  # noqa: BLE001
                print(f"  ! No se pudo buscar tienda ({exc}); se usa {scraper.store_code}")
    elif store == "megamarket":
        scraper = cls(headless=not args.headful, proxy=args.proxy)
    else:
        scraper = cls()
    try:
        return scraper.collect(queries)
    finally:
        if hasattr(scraper, "close"):
            scraper.close()


def cmd_scrape(args) -> None:
    for store in args.stores:
        path = save_snapshot(_scrape_store(store, args), config.RAW_DIR)
        print(f"  -> {path.relative_to(ROOT)}")


def cmd_fx(args) -> None:
    from costovida.fx import fetch_rates, save_rates
    meta = fetch_rates(fallback=config.FX_FALLBACK)
    path = save_rates(meta, config.RAW_DIR)
    r = meta["rates"]
    print(f"1 USD = {r['CRC']:.2f} CRC · {r['RUB']:.2f} RUB  -> {path.relative_to(ROOT)}")


def cmd_analyze(args) -> None:
    from costovida.analysis import build_tables, load_store
    from costovida.export import write_csvs, write_excel
    from costovida.fx import load_rates
    from costovida.report import write_report

    cr_path = Path(args.cr) if args.cr else latest_snapshot(config.RAW_DIR, "maxipali")
    ru_path = Path(args.ru) if args.ru else latest_snapshot(config.RAW_DIR, args.ru_store)
    if not cr_path or not ru_path:
        sys.exit("Faltan snapshots. Ejecuta primero: python main.py scrape")
    fx = load_rates(config.RAW_DIR, args.fx_date)
    print(f"CR: {cr_path.name} · RU: {ru_path.name} · FX: 1 USD = {fx['rates']['CRC']:.2f} CRC / {fx['rates']['RUB']:.2f} RUB")

    tables = build_tables(load_store("cr", cr_path), load_store("ru", ru_path), fx, price_mode=args.precio)
    tag = f"{cr_path.stem.split('_')[-1]}_{args.precio}"
    out = config.OUTPUT_DIR
    write_csvs(tables, out, tag)
    xlsx = write_excel(tables, out / f"costo_vida_{tag}.xlsx")
    langs = args.langs
    html = write_report(tables, out / f"reporte_{tag}.html", langs=langs, default=args.lang)
    if args.split_langs:  # además, un archivo por idioma
        for l in langs:
            write_report(tables, out / f"reporte_{tag}_{l}.html", langs=[l], default=l)

    s = tables["resumen"]
    print("\n" + s.to_string(index=False))
    print(f"\nArchivos en {out.relative_to(ROOT)}/:  {xlsx.name}, {html.name}, CSVs")


def cmd_update(args) -> None:
    """
    Corrida automática completa. Si algo falla, termina con error y NO toca el historial,
    para que la serie temporal nunca mezcle datos incompletos, viejos o con tipo de cambio de respaldo.
    """
    import time

    from costovida.analysis import build_tables, load_store
    from costovida.dashboard import write_dashboard
    from costovida.export import write_csvs, write_excel
    from costovida.fx import fetch_rates, save_rates
    from costovida.history import check_fresh, coverage, record_run
    from costovida.report import write_report

    args.only = None
    snaps, problems = {}, []
    for store in ("maxipali", "magnit"):
        data = _scrape_store(store, args)
        if coverage(data) < args.min_coverage:
            print(f"  ! {store}: cobertura {coverage(data):.0%} < {args.min_coverage:.0%}; reintento en 30 s")
            time.sleep(30)
            data = _scrape_store(store, args)
        cov = coverage(data)
        if cov < args.min_coverage:
            problems.append(f"{store}: solo {cov:.0%} de los productos devolvió resultados (mínimo {args.min_coverage:.0%}). "
                            "¿Bloqueo del sitio o cambio de API?")
        snaps[store] = data
    if problems:
        sys.exit("ERROR: no se actualizó el historial.\n - " + "\n - ".join(problems))

    paths = {s: save_snapshot(d, config.RAW_DIR) for s, d in snaps.items()}
    fx = fetch_rates(fallback=None)            # sin respaldo manual: un valor viejo falsearía la serie
    save_rates(fx, config.RAW_DIR)
    if fx.get("fallback_used"):
        sys.exit("ERROR: tipo de cambio de respaldo; no se actualizó el historial.")
    cr, ru = load_store("cr", paths["maxipali"]), load_store("ru", paths["magnit"])
    issues = check_fresh(cr, ru, fx)
    if issues:
        sys.exit("ERROR: datos no comparables; no se actualizó el historial.\n - " + "\n - ".join(issues))

    for mode in ("actual", "regular"):
        tables = build_tables(cr, ru, fx, price_mode=mode)
        day = record_run(tables, cr, ru, fx, mode, config.HISTORY_DIR)
        tag = f"{day}_{mode}"
        write_csvs(tables, config.OUTPUT_DIR, tag)
        write_excel(tables, config.OUTPUT_DIR / f"costo_vida_{tag}.xlsx")
        if mode == "actual":
            config.DOCS_DIR.mkdir(parents=True, exist_ok=True)
            write_report(tables, config.DOCS_DIR / "reporte.html", langs=["es", "en", "ru"], default="es")
            print("\n" + tables["resumen"].to_string(index=False))
    out = write_dashboard(config.HISTORY_DIR, config.DOCS_DIR)
    print(f"\nHistorial actualizado ({day}) · panel: {_rel(out)}")


def cmd_import_history(args) -> None:
    from costovida.history import import_snapshots
    done = import_snapshots(config.RAW_DIR, config.HISTORY_DIR)
    print(f"{len(done)} fecha(s) importada(s) a {_rel(config.HISTORY_DIR)}/")


def cmd_dashboard(args) -> None:
    from costovida.dashboard import write_dashboard
    out = write_dashboard(config.HISTORY_DIR, config.DOCS_DIR, link_report=(config.DOCS_DIR / "reporte.html").exists())
    print(f"-> {_rel(out)}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_scrape_args(p):
        p.add_argument("--stores", nargs="+", default=["maxipali", "magnit"], choices=list(STORES))
        p.add_argument("--only", nargs="+", help="solo estos ids de la canasta (para pruebas)")
        p.add_argument("--magnit-store", help="código de tienda Magnit (por defecto: la más cercana al centro de Kazán)")
        p.add_argument("--browser", action="store_true", help="Magnit: usar Playwright en vez de requests")
        p.add_argument("--headful", action="store_true", help="MegaMarket: mostrar navegador para elegir dirección")
        p.add_argument("--proxy", help="MegaMarket: proxy, p.ej. socks5://host:port (IP rusa)")

    def add_analyze_args(p):
        p.add_argument("--cr", help="snapshot de MaxiPalí (json)")
        p.add_argument("--ru", help="snapshot de la tienda rusa (json)")
        p.add_argument("--ru-store", default="magnit", choices=["magnit", "megamarket"])
        p.add_argument("--precio", default="actual", choices=["actual", "regular"])
        p.add_argument("--fx-date", help="usar fx_YYYY-MM-DD.json específico")
        p.add_argument("--langs", nargs="+", default=["es", "en", "ru"], choices=["es", "en", "ru"],
                       help="idiomas del reporte HTML (con selector si son varios)")
        p.add_argument("--lang", default="es", choices=["es", "en", "ru"], help="idioma visible al abrir el reporte")
        p.add_argument("--split-langs", action="store_true", help="además, generar un HTML por idioma")

    add_scrape_args(sub.add_parser("scrape", help="descargar precios"))
    sub.add_parser("fx", help="descargar tipo de cambio")
    add_analyze_args(sub.add_parser("analyze", help="generar comparación, Excel y reporte"))
    p_up = sub.add_parser("update", help="scrape + fx + historial + panel (para automatizar)")
    add_scrape_args(p_up)
    p_up.add_argument("--min-coverage", type=float, default=0.7,
                      help="fracción mínima de productos con resultados para aceptar la descarga (0-1)")
    sub.add_parser("import-history", help="crear el historial a partir de los snapshots de data/raw/")
    sub.add_parser("dashboard", help="regenerar el panel (docs/) desde el historial")
    p_all = sub.add_parser("all", help="scrape + fx + analyze")
    add_scrape_args(p_all)
    add_analyze_args(p_all)

    args = ap.parse_args(argv)
    if args.cmd == "scrape":
        cmd_scrape(args)
    elif args.cmd == "fx":
        cmd_fx(args)
    elif args.cmd == "analyze":
        cmd_analyze(args)
    elif args.cmd == "update":
        cmd_update(args)
    elif args.cmd == "import-history":
        cmd_import_history(args)
    elif args.cmd == "dashboard":
        cmd_dashboard(args)
    else:
        cmd_scrape(args)
        cmd_fx(args)
        cmd_analyze(args)


if __name__ == "__main__":
    main()
