"""
Panel web estático (HTML + SVG, sin JavaScript pesado ni dependencias externas).

Lee el historial de `data/history/` y genera:
  docs/index.html            panel trilingüe (ES/EN/RU) con la evolución en el tiempo
  docs/img/*.svg             gráficos sueltos (para el README)
  docs/data/*.csv            copia de los CSV del historial para descargar

Los gráficos son SVG generados en Python: se ven igual en cualquier navegador, aceptan modo
oscuro y cada punto tiene un tooltip (`<title>`) al pasar el cursor.
"""
from __future__ import annotations

import math
import shutil
from datetime import date as _date
from html import escape
from pathlib import Path

import pandas as pd

from .history import CATEGORIAS, PRODUCTOS, SERIE, load_history
from .i18n import LANGS, LANG_LABELS, category_name, product_name

CR_COLOR, RU_COLOR = "#1f6feb", "#e8590c"        # azul = Costa Rica, naranja = Kazán
OK_COLOR = "#0b7285"
FONT = "system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"

# ------------------------------------------------------------------ textos
S = {
    "title": {"es": "Costo de vida: Costa Rica vs Kazán", "en": "Cost of living: Costa Rica vs Kazan",
              "ru": "Стоимость жизни: Коста-Рика и Казань"},
    "sub": {"es": "Canasta de supermercado de 1 adulto (MaxiPalí vs Magnit), convertida a dólares. Se actualiza automáticamente.",
            "en": "One adult's monthly grocery basket (MaxiPalí vs Magnit), converted to US dollars. Updated automatically.",
            "ru": "Месячная продуктовая корзина на 1 взрослого (MaxiPalí и Магнит) в долларах США. Обновляется автоматически."},
    "updated": {"es": "Última actualización", "en": "Last update", "ru": "Последнее обновление"},
    "runs": {"es": "mediciones", "en": "measurements", "ru": "измерений"},
    "kpi_cr": {"es": "Costa Rica (canasta económica)", "en": "Costa Rica (budget basket)", "ru": "Коста-Рика (эконом-корзина)"},
    "kpi_ru": {"es": "Kazán (canasta económica)", "en": "Kazan (budget basket)", "ru": "Казань (эконом-корзина)"},
    "kpi_dif": {"es": "Kazán vs Costa Rica", "en": "Kazan vs Costa Rica", "ru": "Казань к Коста-Рике"},
    "kpi_fx": {"es": "Tipo de cambio (1 USD)", "en": "Exchange rate (1 USD)", "ru": "Курс (1 USD)"},
    "vs_prev": {"es": "vs medición anterior", "en": "vs previous measurement", "ru": "к предыдущему измерению"},
    "c_basket": {"es": "Costo mensual de la canasta (USD)", "en": "Monthly basket cost (USD)",
                 "ru": "Месячная стоимость корзины (USD)"},
    "c_diff": {"es": "Diferencia: Kazán vs Costa Rica (%)", "en": "Difference: Kazan vs Costa Rica (%)",
               "ru": "Разница: Казань к Коста-Рике (%)"},
    "c_index": {"es": "Precios locales vs tipo de cambio (índice, base 100)",
                "en": "Local prices vs exchange rate (index, base 100)",
                "ru": "Местные цены и курс валют (индекс, база 100)"},
    "c_cat": {"es": "Costo mensual por categoría (USD, última medición)",
              "en": "Monthly cost by category (USD, latest)", "ru": "Месячные расходы по категориям (USD, последнее)"},
    "c_prod": {"es": "Productos: dónde Kazán es más barato / más caro (%, última medición)",
               "en": "Products: where Kazan is cheaper / pricier (%, latest)",
               "ru": "Товары: где Казань дешевле / дороже (%, последнее)"},
    "movers": {"es": "Mayores cambios de precio desde la medición anterior (moneda local)",
               "en": "Biggest price changes since the previous measurement (local currency)",
               "ru": "Крупнейшие изменения цен с прошлого измерения (в местной валюте)"},
    "mv_prod": {"es": "Producto", "en": "Product", "ru": "Товар"},
    "mv_cr": {"es": "Costa Rica (₡)", "en": "Costa Rica (₡)", "ru": "Коста-Рика (₡)"},
    "mv_ru": {"es": "Kazán (₽)", "en": "Kazan (₽)", "ru": "Казань (₽)"},
    "mv_note": {"es": "* El producto más barato cambió de marca o tamaño; el cambio puede no ser inflación.",
                "en": "* The cheapest match changed brand or size; the change may not be inflation.",
                "ru": "* Самый дешёвый вариант сменил марку или фасовку; это может быть не инфляция."},
    "cheaper": {"es": "Kazán más barato", "en": "Kazan cheaper", "ru": "Казань дешевле"},
    "pricier": {"es": "Kazán más caro", "en": "Kazan pricier", "ru": "Казань дороже"},
    "cr": {"es": "Costa Rica", "en": "Costa Rica", "ru": "Коста-Рика"},
    "ru": {"es": "Kazán", "en": "Kazan", "ru": "Казань"},
    "cr_loc": {"es": "Precios CR (₡)", "en": "CR prices (₡)", "ru": "Цены КР (₡)"},
    "ru_loc": {"es": "Precios Kazán (₽)", "en": "Kazan prices (₽)", "ru": "Цены Казани (₽)"},
    "fx_crc": {"es": "₡ por USD", "en": "₡ per USD", "ru": "₡ за USD"},
    "fx_rub": {"es": "₽ por USD", "en": "₽ per USD", "ru": "₽ за USD"},
    "idx_note": {"es": "Si el tipo de cambio se mueve más que los precios, la diferencia en dólares cambia aunque los precios en tienda casi no cambien.",
                 "en": "When the exchange rate moves more than shelf prices, the dollar gap changes even if store prices barely move.",
                 "ru": "Если курс меняется сильнее цен, разница в долларах меняется, даже когда цены в магазинах почти не меняются."},
    "first": {"es": "Solo hay una medición por ahora: las líneas aparecerán cuando haya más datos.",
              "en": "There is only one measurement so far: lines will appear as more data comes in.",
              "ru": "Пока есть только одно измерение: линии появятся по мере накопления данных."},
    "basket_note": {"es": "Los gráficos de evolución usan los {n} productos presentes en todas las mediciones, para que la canasta sea comparable en el tiempo.",
                    "en": "Trend charts use the {n} products present in every measurement, so the basket stays comparable over time.",
                    "ru": "Графики динамики используют {n} товаров, присутствующих во всех измерениях, чтобы корзина оставалась сопоставимой."},
    "method": {"es": "Metodología y límites", "en": "Method and limits", "ru": "Методология и ограничения"},
    "method_txt": {
        "es": "Canasta económica = el producto más barato por unidad que cumple la descripción en cada tienda, ponderado por el consumo mensual de 1 adulto. No son productos idénticos (marcas y calidades difieren) y solo mide compras de supermercado; no incluye vivienda, transporte ni salarios. Precios con promociones vigentes; muchas de Magnit requieren tarjeta de fidelidad.",
        "en": "Budget basket = the cheapest per-unit product matching the description in each store, weighted by one adult's monthly consumption. Products are not identical (brands and quality differ) and only grocery purchases are measured: housing, transport and wages are not included. Prices include current promotions; many Magnit deals require a loyalty card.",
        "ru": "Эконом-корзина — самый дешёвый по цене за единицу товар, подходящий под описание, в каждом магазине, с весами по месячному потреблению 1 взрослого. Товары не идентичны (марки и качество различаются); учитываются только покупки в супермаркетах: жильё, транспорт и зарплаты не входят. Цены с учётом действующих акций; многие акции Магнита требуют карту лояльности."},
    "dl": {"es": "Descargas", "en": "Downloads", "ru": "Загрузки"},
    "full_report": {"es": "Reporte detallado (última medición)", "en": "Detailed report (latest)", "ru": "Подробный отчёт (последнее)"},
    "store_ru": {"es": "Tienda Kazán", "en": "Kazan store", "ru": "Магазин в Казани"},
}


def tr(key: str, lang: str, **kw) -> str:
    return S[key][lang].format(**kw) if kw else S[key][lang]


# ------------------------------------------------------------------ utilidades
def usd(x: float) -> str:
    return f"${x:,.2f}"


def pct(x: float) -> str:
    return f"{x:+.1f} %".replace("-", "−")


def _nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    if hi - lo < 1e-9:
        pad = abs(hi) * 0.1 or 1.0
        lo, hi = lo - pad, hi + pad
    raw = (hi - lo) / (n - 1)
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    t, out = math.floor(lo / step) * step, []
    while t <= math.ceil(hi / step) * step + step * 1e-9:
        out.append(round(t, 10))
        t += step
    return out


def _fmt_tick(v: float) -> str:
    return f"{v:,.0f}" if abs(v) >= 100 or float(v).is_integer() else f"{v:,.1f}"


_STYLE = (
    "<style>"
    f"text{{font-family:{FONT};font-size:11px}}"
    ".ax{fill:var(--muted,#5b6472)}.tt{fill:var(--text,#1c2430);font-size:12px}"
    ".grid{stroke:var(--grid,#e3e7ee);stroke-width:1}.zero{stroke:var(--muted,#5b6472);stroke-width:1.2}"
    ".bgfill{fill:var(--bg,#fff)}"
    "</style>"
)


def _svg(w: int, h: int, body: str, standalone: bool, label: str) -> str:
    ns = ' xmlns="http://www.w3.org/2000/svg"' if standalone else ""
    bg = f'<rect class="bgfill" width="{w}" height="{h}" rx="8"/>' if standalone else ""
    return (f'<svg{ns} viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{escape(label)}" '
            f'style="max-width:{w}px">{_STYLE}{bg}{body}</svg>')


def _legend(entries, x0: int, y0: int, max_w: int) -> tuple[str, int]:
    """entries: [(label, color, dashed)] -> (svg, filas)"""
    out, x, y, rows = [], x0, y0, 1
    for label, color, dashed in entries:
        w = 44 + len(label) * 7.4
        if x + w > x0 + max_w and x > x0:
            x, y, rows = x0, y + 18, rows + 1
        dash = ' stroke-dasharray="5 3"' if dashed else ""
        out.append(f'<line x1="{x}" x2="{x + 22}" y1="{y}" y2="{y}" stroke="{color}" stroke-width="2.4"{dash}/>'
                   f'<text class="tt" x="{x + 28}" y="{y + 4}">{escape(label)}</text>')
        x += w
    return "".join(out), rows


# ------------------------------------------------------------------ gráficos
def line_chart(series: list[dict], *, label: str, y_fmt=_fmt_tick, hover_fmt=None, zero_line: bool = False,
               standalone: bool = False, w: int = 720, h: int = 320) -> str:
    """series: [{name, color, dashed?, points: [(YYYY-MM-DD, valor)]}]"""
    hover_fmt = hover_fmt or y_fmt
    ml, mr, mb = 58, 18, 34
    legend, rows = _legend([(s["name"], s["color"], s.get("dashed", False)) for s in series], ml, 14, w - ml - mr)
    mt = 16 + rows * 18
    dates = sorted({d for s in series for d, _ in s["points"]})
    ords = {d: _date.fromisoformat(d).toordinal() for d in dates}
    lo_x, hi_x = min(ords.values()), max(ords.values())
    vals = [v for s in series for _, v in s["points"]]
    lo, hi = min(vals), max(vals)
    if zero_line:
        lo, hi = min(lo, 0), max(hi, 0)
    ticks = _nice_ticks(lo, hi)
    y0, y1 = ticks[0], ticks[-1]
    px = lambda d: ml + ((w - ml - mr) / 2 if hi_x == lo_x else (ords[d] - lo_x) / (hi_x - lo_x) * (w - ml - mr))  # noqa: E731
    py = lambda v: mt + (y1 - v) / (y1 - y0) * (h - mt - mb)  # noqa: E731

    g = [legend]
    for t in ticks:
        g.append(f'<line class="grid" x1="{ml}" x2="{w - mr}" y1="{py(t):.1f}" y2="{py(t):.1f}"/>'
                 f'<text class="ax" x="{ml - 8}" y="{py(t) + 4:.1f}" text-anchor="end">{y_fmt(t)}</text>')
    if zero_line and y0 < 0 < y1:
        g.append(f'<line class="zero" x1="{ml}" x2="{w - mr}" y1="{py(0):.1f}" y2="{py(0):.1f}"/>')
    step = max(1, math.ceil(len(dates) / 6))
    for i, d in enumerate(dates):
        if i % step == 0 or i == len(dates) - 1:
            anchor = "start" if (i == 0 and len(dates) > 1) else "end" if (i == len(dates) - 1 and len(dates) > 1) else "middle"
            g.append(f'<text class="ax" x="{px(d):.1f}" y="{h - 12}" text-anchor="{anchor}">{d}</text>')
    for s in series:
        pts = s["points"]
        dash = ' stroke-dasharray="6 4"' if s.get("dashed") else ""
        if len(pts) > 1:
            path = " ".join(f"{'M' if i == 0 else 'L'}{px(d):.1f},{py(v):.1f}" for i, (d, v) in enumerate(pts))
            g.append(f'<path d="{path}" fill="none" stroke="{s["color"]}" stroke-width="2.4"{dash} '
                     f'stroke-linejoin="round" stroke-linecap="round"/>')
        r = 3.2 if len(pts) > 12 else 4.5
        for d, v in pts:
            g.append(f'<circle cx="{px(d):.1f}" cy="{py(v):.1f}" r="{r}" fill="{s["color"]}">'
                     f'<title>{escape(s["name"])} · {d}: {escape(hover_fmt(v))}</title></circle>')
    return _svg(w, h, "".join(g), standalone, label)


def category_bars(cats: pd.DataFrame, lang: str, *, standalone: bool = False, w: int = 720) -> str:
    rows = cats.reset_index(drop=True)
    left, right, row_h = 180, 70, 38
    h = 44 + len(rows) * row_h
    legend, _ = _legend([(tr("cr", lang), CR_COLOR, False), (tr("ru", lang), RU_COLOR, False)], left, 14, w - left)
    vmax = max(rows[["cr_usd", "ru_usd"]].max()) or 1
    sc = (w - left - right) / vmax
    g = [legend]
    for i, r in rows.iterrows():
        y = 34 + i * row_h
        g.append(f'<text class="tt" x="{left - 10}" y="{y + 21}" text-anchor="end">{escape(category_name(r["categoria"], lang))}</text>')
        for j, (col, color, who) in enumerate((("cr_usd", CR_COLOR, "cr"), ("ru_usd", RU_COLOR, "ru"))):
            bw = max(float(r[col]) * sc, 1)
            by = y + 4 + j * 15
            g.append(f'<rect x="{left}" y="{by}" width="{bw:.1f}" height="12" rx="2" fill="{color}">'
                     f'<title>{escape(category_name(r["categoria"], lang))} · {tr(who, lang)}: {usd(r[col])}</title></rect>'
                     f'<text class="ax" x="{left + bw + 5:.1f}" y="{by + 10}">{usd(r[col])}</text>')
    return _svg(w, h, "".join(g), standalone, tr("c_cat", lang))


def product_bars(comp: pd.DataFrame, lang: str, k: int = 8, *, standalone: bool = False, w: int = 720) -> str:
    d = comp.dropna(subset=["dif_pct"]).sort_values("dif_pct")
    pick = pd.concat([d.head(k), d.tail(k)]).drop_duplicates("id")
    rows = pick.reset_index(drop=True)
    left, right, row_h = 190, 74, 22
    h = 44 + len(rows) * row_h
    amax = max(abs(rows["dif_pct"]).max(), 10)
    half = (w - left - right) / 2
    cx = left + half
    sc = half / amax
    legend, _ = _legend([(tr("cheaper", lang), OK_COLOR, False), (tr("pricier", lang), RU_COLOR, False)], left, 14, w - left)
    g = [legend, f'<line class="zero" x1="{cx:.1f}" x2="{cx:.1f}" y1="30" y2="{h - 6}"/>']
    for i, r in rows.iterrows():
        y = 36 + i * row_h
        v = float(r["dif_pct"])
        name = product_name(r["id"], r["producto"] if "producto" in r else r["id"], lang)
        color = OK_COLOR if v < 0 else RU_COLOR
        bw = abs(v) * sc
        x = cx - bw if v < 0 else cx
        lx = x - 5 if v < 0 else x + bw + 5
        g.append(f'<text class="tt" x="{left - 10}" y="{y + 12}" text-anchor="end">{escape(name)}</text>'
                 f'<rect x="{x:.1f}" y="{y}" width="{max(bw, 1):.1f}" height="15" rx="2" fill="{color}">'
                 f'<title>{escape(name)}: {pct(v)}</title></rect>'
                 f'<text class="ax" x="{lx:.1f}" y="{y + 12}" text-anchor="{"end" if v < 0 else "start"}">{pct(v)}</text>')
    return _svg(w, h, "".join(g), standalone, tr("c_prod", lang))


# ------------------------------------------------------------------ datos derivados
def constant_basket(prods: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Canasta con los productos que tienen dato en ambos países en TODAS las mediciones."""
    ok = prods.dropna(subset=["cr_precio_unit_usd", "ru_precio_unit_usd"])
    n_dates = prods["fecha"].nunique()
    ids = ok.groupby("id")["fecha"].nunique()
    ids = ids[ids == n_dates].index
    k = ok[ok["id"].isin(ids)].copy()
    q = k["cantidad_mes"]
    k["cr_usd"], k["ru_usd"] = k["cr_precio_unit_usd"] * q, k["ru_precio_unit_usd"] * q
    k["cr_loc"], k["ru_loc"] = k["cr_precio_unit_crc"] * q, k["ru_precio_unit_rub"] * q
    by = k.groupby("fecha")[["cr_usd", "ru_usd", "cr_loc", "ru_loc"]].sum().reset_index()
    by["dif_pct"] = (by["ru_usd"] / by["cr_usd"] - 1) * 100
    return by, len(ids)


def movers(prods: pd.DataFrame, top: int = 10) -> pd.DataFrame | None:
    dates = sorted(prods["fecha"].unique())
    if len(dates) < 2:
        return None
    a = prods[prods["fecha"] == dates[-2]].set_index("id")
    b = prods[prods["fecha"] == dates[-1]].set_index("id")
    j = b.join(a, lsuffix="", rsuffix="_prev", how="inner")
    j["d_cr"] = (j["cr_precio_unit_crc"] / j["cr_precio_unit_crc_prev"] - 1) * 100
    j["d_ru"] = (j["ru_precio_unit_rub"] / j["ru_precio_unit_rub_prev"] - 1) * 100
    j["chg_cr"] = j["cr_producto"] != j["cr_producto_prev"]
    j["chg_ru"] = j["ru_producto"] != j["ru_producto_prev"]
    j["score"] = j[["d_cr", "d_ru"]].abs().max(axis=1)
    return j.dropna(subset=["score"]).sort_values("score", ascending=False).head(top).reset_index()


# ------------------------------------------------------------------ página
_CSS = """
:root{--bg:#f6f8fb;--card:#fff;--text:#1c2430;--muted:#5b6472;--grid:#e3e7ee;--line:#dde3ec;--accent:#1f6feb}
@media (prefers-color-scheme:dark){:root{--bg:#10151c;--card:#171e28;--text:#e6ebf2;--muted:#9aa5b4;--grid:#2a3442;--line:#2a3442;--accent:#6ea8ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 %s}
.wrap{max-width:900px;margin:0 auto;padding:20px 16px 48px}
header{display:flex;flex-wrap:wrap;gap:8px 16px;justify-content:space-between;align-items:flex-start}
h1{font-size:1.55rem;margin:.2em 0 .1em}h2{font-size:1.05rem;margin:0 0 10px}
.sub{color:var(--muted);margin:0 0 6px}.langs button{background:var(--card);color:var(--text);border:1px solid var(--line);
padding:4px 10px;border-radius:6px;cursor:pointer;font:inherit}.langs button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:18px 0}
.kpi,.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.kpi .l{color:var(--muted);font-size:.8rem}.kpi .v{font-size:1.65rem;font-weight:700;line-height:1.25}.kpi .d{font-size:.8rem;color:var(--muted)}
.card{margin:14px 0}.note{color:var(--muted);font-size:.85rem;margin:8px 0 0}
table{border-collapse:collapse;width:100%%;font-size:.9rem}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}th{color:var(--muted);font-weight:600}
a{color:var(--accent)}details summary{cursor:pointer;font-weight:600}.lang{display:none}
html[data-lang=es] .lang[lang=es],html[data-lang=en] .lang[lang=en],html[data-lang=ru] .lang[lang=ru]{display:block}
""" % FONT

_JS = """
(function(){var L=['es','en','ru'],q=new URLSearchParams(location.search).get('lang'),s;
var st='';try{st=localStorage.getItem('lang')}catch(e){}
s=q||st||(navigator.language||'es').slice(0,2);if(L.indexOf(s)<0)s='es';
function set(l){document.documentElement.dataset.lang=l;document.documentElement.lang=l;
try{localStorage.setItem('lang',l)}catch(e){}
document.querySelectorAll('.langs button').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.l===l)})}
document.querySelectorAll('.langs button').forEach(function(b){b.onclick=function(){set(b.dataset.l)}});set(s)})();
"""


def _delta(cur: float, prev: float | None, lang: str, kind: str = "usd") -> str:
    if prev is None:
        return "&nbsp;"
    d = cur - prev
    txt = f"{'+' if d >= 0 else '−'}${abs(d):,.2f}" if kind == "usd" else f"{d:+.1f} pp".replace("-", "−")
    return f"{txt} {tr('vs_prev', lang)}"


def _page_lang(lang: str, data: dict, charts: dict, link_report: bool) -> str:
    serie, last, prev = data["serie"], data["last"], data["prev"]
    n_runs = len(serie)
    kp = []
    for label, val, d in (
        ("kpi_cr", usd(last["cr_usd"]), _delta(last["cr_usd"], prev["cr_usd"] if prev is not None else None, lang)),
        ("kpi_ru", usd(last["ru_usd"]), _delta(last["ru_usd"], prev["ru_usd"] if prev is not None else None, lang)),
        ("kpi_dif", pct(last["dif_pct"]), _delta(last["dif_pct"], prev["dif_pct"] if prev is not None else None, lang, "pp")),
        ("kpi_fx", f"₡{last['usd_crc']:,.1f} · {last['usd_rub']:,.1f} ₽", "&nbsp;"),
    ):
        kp.append(f'<div class="kpi"><div class="l">{tr(label, lang)}</div><div class="v">{val}</div><div class="d">{d}</div></div>')

    def card(title_key: str, svg: str, note: str = "") -> str:
        n = f'<p class="note">{note}</p>' if note else ""
        return f'<section class="card"><h2>{tr(title_key, lang)}</h2>{svg}{n}</section>'

    first = tr("first", lang) if n_runs < 2 else ""
    out = [
        f'<div class="lang" lang="{lang}">',
        f'<header><div><h1>{tr("title", lang)}</h1><p class="sub">{tr("sub", lang)}</p>'
        f'<p class="sub">{tr("updated", lang)}: <b>{last["fecha"]}</b> · {n_runs} {tr("runs", lang)}'
        f'{" · " + tr("store_ru", lang) + ": " + escape(str(data["store_addr"])) if data["store_addr"] else ""}</p></div>'
        f'<div class="langs">{"".join(f"<button data-l={l} aria-pressed=false>{LANG_LABELS[l]}</button>" for l in LANGS)}</div></header>',
        f'<div class="kpis">{"".join(kp)}</div>',
        card("c_basket", charts["basket"][lang], f"{first} {tr('basket_note', lang, n=data['n_const'])}".strip()),
        card("c_diff", charts["diff"][lang]),
        card("c_index", charts["index"][lang], tr("idx_note", lang)),
        card("c_cat", charts["cats"][lang]),
        card("c_prod", charts["prods"][lang]),
    ]
    mv = data["movers"]
    if mv is not None and len(mv):
        rows = []
        for _, r in mv.iterrows():
            name = product_name(r["id"], r["id"], lang)

            def cell(d, chg):
                return "—" if pd.isna(d) else f"{pct(d)}{' *' if chg else ''}"
            rows.append(f"<tr><td>{escape(name)}</td><td>{cell(r['d_cr'], r['chg_cr'])}</td><td>{cell(r['d_ru'], r['chg_ru'])}</td></tr>")
        out.append(f'<section class="card"><h2>{tr("movers", lang)}</h2><table><thead><tr><th>{tr("mv_prod", lang)}</th>'
                   f'<th>{tr("mv_cr", lang)}</th><th>{tr("mv_ru", lang)}</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'
                   f'<p class="note">{tr("mv_note", lang)}</p></section>')
    dl = [f'<a href="data/{n}">{n}</a>' for n in (SERIE, CATEGORIAS, PRODUCTOS)]
    if link_report:
        dl.insert(0, f'<a href="reporte.html?lang={lang}">{tr("full_report", lang)}</a>')
    out.append(f'<section class="card"><details><summary>{tr("method", lang)}</summary><p class="note">{tr("method_txt", lang)}</p></details>'
               f'<p class="note"><b>{tr("dl", lang)}:</b> {" · ".join(dl)}</p></section></div>')
    return "".join(out)


def build_charts(hist: dict[str, pd.DataFrame], lang: str, *, standalone: bool = False) -> tuple[dict, dict]:
    """Devuelve (gráficos del idioma, datos derivados)."""
    serie, prods = hist["serie"], hist["productos"]
    const, n_const = constant_basket(prods)
    dates = const["fecha"].tolist()
    pts = lambda col: list(zip(const["fecha"], const[col]))  # noqa: E731
    base = serie.set_index("fecha")
    fx_c = [(d, base.loc[d, "usd_crc"]) for d in dates]
    fx_r = [(d, base.loc[d, "usd_rub"]) for d in dates]
    idx = lambda p: [(d, v / p[0][1] * 100) for d, v in p]  # noqa: E731
    lc, lr = pts("cr_loc"), pts("ru_loc")
    kw = {"standalone": standalone}
    charts = {
        "basket": line_chart([{"name": tr("cr", lang), "color": CR_COLOR, "points": pts("cr_usd")},
                              {"name": tr("ru", lang), "color": RU_COLOR, "points": pts("ru_usd")}],
                             label=tr("c_basket", lang), y_fmt=lambda v: f"${v:,.0f}", hover_fmt=usd, **kw),
        "diff": line_chart([{"name": tr("kpi_dif", lang), "color": OK_COLOR, "points": pts("dif_pct")}],
                           label=tr("c_diff", lang), y_fmt=lambda v: f"{v:+.0f} %".replace("-", "−"),
                           hover_fmt=pct, zero_line=True, **kw),
        "index": line_chart([{"name": tr("cr_loc", lang), "color": CR_COLOR, "points": idx(lc)},
                             {"name": tr("ru_loc", lang), "color": RU_COLOR, "points": idx(lr)},
                             {"name": tr("fx_crc", lang), "color": CR_COLOR, "dashed": True, "points": idx(fx_c)},
                             {"name": tr("fx_rub", lang), "color": RU_COLOR, "dashed": True, "points": idx(fx_r)}],
                            label=tr("c_index", lang), y_fmt=lambda v: f"{v:.0f}",
                            hover_fmt=lambda v: f"{v:.1f}", **kw),
    }
    last_date = serie["fecha"].iloc[-1]
    cats = hist["categorias"][hist["categorias"]["fecha"] == last_date]
    charts["cats"] = category_bars(cats, lang, **kw)
    lastp = prods[prods["fecha"] == last_date].copy()
    lastp["dif_pct"] = (lastp["ru_precio_unit_usd"] / lastp["cr_precio_unit_usd"] - 1) * 100
    lastp["producto"] = lastp["id"]
    charts["prods"] = product_bars(lastp, lang, **kw)
    return charts, {"n_const": n_const}


def build_html(hist: dict[str, pd.DataFrame], link_report: bool = True) -> str:
    serie = hist["serie"]
    if serie.empty:
        raise ValueError("El historial está vacío")
    last = serie.iloc[-1]
    prev = serie.iloc[-2] if len(serie) > 1 else None
    addr = str(last.get("direccion_ru", "") or "") if "direccion_ru" in serie.columns else ""
    addr = "" if addr == "nan" else addr
    per_lang, n_const = {}, 0
    for lang in LANGS:
        c, extra = build_charts(hist, lang)
        per_lang[lang], n_const = c, extra["n_const"]
    charts = {k: {l: per_lang[l][k] for l in LANGS} for k in per_lang["es"]}
    data = {"serie": serie, "last": last, "prev": prev, "n_const": n_const, "movers": movers(hist["productos"]),
            "store_addr": addr}
    body = "".join(_page_lang(l, data, charts, link_report) for l in LANGS)
    return (f'<!doctype html><html lang="es" data-lang="es"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{S["title"]["es"]} · {S["title"]["en"]}</title><style>{_CSS}</style></head>'
            f'<body><div class="wrap">{body}</div><script>{_JS}</script></body></html>')


def write_dashboard(history_dir: Path, docs_dir: Path, mode: str = "actual", link_report: bool = True) -> Path:
    hist = load_history(history_dir, mode)
    docs_dir = Path(docs_dir)
    (docs_dir / "img").mkdir(parents=True, exist_ok=True)
    (docs_dir / "data").mkdir(parents=True, exist_ok=True)
    (docs_dir / ".nojekyll").write_text("", encoding="utf-8")
    for name in (SERIE, CATEGORIAS, PRODUCTOS):
        shutil.copyfile(Path(history_dir) / name, docs_dir / "data" / name)
    for lang in LANGS:  # gráficos sueltos para el README
        charts, _ = build_charts(hist, lang, standalone=True)
        for key, fname in (("basket", "canasta"), ("diff", "diferencia"), ("index", "indice"),
                           ("cats", "categorias"), ("prods", "productos")):
            (docs_dir / "img" / f"{fname}_{lang}.svg").write_text(charts[key], encoding="utf-8")
    out = docs_dir / "index.html"
    out.write_text(build_html(hist, link_report), encoding="utf-8")
    return out
