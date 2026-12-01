"""
Reporte HTML autocontenido (sin dependencias externas): KPIs, gráficos SVG con
tooltips, y tabla completa. Soporta modo claro/oscuro y tres idiomas
(español, inglés, ruso) con selector dentro de la misma página.
"""
from __future__ import annotations

import html
import math
from datetime import datetime
from pathlib import Path

import pandas as pd

from .i18n import LANG_LABELS, LANGS, category_name, product_name, t, unit_name

CSS = """
:root{
  --page:#f9f9f7; --surface:#fcfcfb; --ink:#0b0b0b; --ink2:#52514e; --muted:#8a8984;
  --grid:#e7e6e2; --border:#e2e1dc; --cr:#2a78d6; --ru:#eb6834;
  --neg:#2a78d6; --pos:#e34948; --mid:#f0efec; --chip:#f0efec;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --page:#0d0d0d; --surface:#1a1a19; --ink:#f0efec; --ink2:#c3c2b7; --muted:#8f8e86;
    --grid:#2c2c2a; --border:#2f2f2c; --cr:#3987e5; --ru:#d95926;
    --neg:#3987e5; --pos:#e66767; --mid:#383835; --chip:#262624;
  }
}
:root[data-theme="dark"]{
  --page:#0d0d0d; --surface:#1a1a19; --ink:#f0efec; --ink2:#c3c2b7; --muted:#8f8e86;
  --grid:#2c2c2a; --border:#2f2f2c; --cr:#3987e5; --ru:#d95926;
  --neg:#3987e5; --pos:#e66767; --mid:#383835; --chip:#262624;
}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:28px;margin:0 0 4px;letter-spacing:-.01em}
h2{font-size:19px;margin:40px 0 4px}
p.sub,.note{color:var(--ink2);margin:0 0 16px}
.note{font-size:13px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:24px 0}
.kpi{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:16px}
.kpi .lbl{font-size:13px;color:var(--ink2);display:flex;align-items:center;gap:8px}
.kpi .val{font-size:30px;font-weight:650;margin-top:4px;font-variant-numeric:tabular-nums}
.kpi .det{font-size:13px;color:var(--muted)}
.sw{display:inline-block;width:10px;height:10px;border-radius:3px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:16px;margin-top:12px;overflow-x:auto}
.legend{display:flex;gap:16px;font-size:13px;color:var(--ink2);margin-bottom:8px;flex-wrap:wrap}
.legend span{display:inline-flex;align-items:center;gap:6px}
svg text{fill:var(--ink2);font-size:12px}
svg .val{fill:var(--ink);font-size:12px;font-variant-numeric:tabular-nums}
svg .grid{stroke:var(--grid);stroke-width:1}
svg .axis{stroke:var(--muted);stroke-width:1}
.bar-cr{fill:var(--cr)} .bar-ru{fill:var(--ru)} .bar-neg{fill:var(--neg)} .bar-pos{fill:var(--pos)}
svg .hit{fill:transparent} svg g.m:hover .hit{fill:var(--chip);opacity:.6}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th,td{padding:6px 8px;border-bottom:1px solid var(--border);text-align:right;vertical-align:top}
th{color:var(--ink2);font-weight:600;position:sticky;top:0;background:var(--surface)}
td.l,th.l{text-align:left}
td small{color:var(--muted);display:block;max-width:260px;white-space:normal}
a{color:var(--cr)}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;background:var(--chip);font-size:12px}
#tip{position:fixed;pointer-events:none;background:var(--surface);color:var(--ink);border:1px solid var(--border);
  border-radius:8px;padding:8px 10px;font-size:12px;box-shadow:0 4px 16px rgba(0,0,0,.12);display:none;max-width:280px;z-index:9}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
.filters button{border:1px solid var(--border);background:var(--surface);color:var(--ink2);border-radius:999px;padding:4px 12px;font:inherit;font-size:13px;cursor:pointer}
.filters button[aria-pressed="true"]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
footer{margin-top:48px;color:var(--muted);font-size:12px}
.topbar{display:flex;justify-content:flex-end;margin-bottom:12px}
.langs{display:inline-flex;border:1px solid var(--border);border-radius:999px;overflow:hidden;background:var(--surface)}
.langs button{border:0;background:transparent;color:var(--ink2);font:inherit;font-size:13px;padding:5px 14px;cursor:pointer}
.langs button[aria-pressed="true"]{background:var(--ink);color:var(--surface)}
.lang-pane[hidden]{display:none}
"""

JS = """
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
  el.addEventListener('mousemove',e=>{tip.innerHTML=el.dataset.tip;tip.style.display='block';
    const x=Math.min(e.clientX+14,innerWidth-tip.offsetWidth-8);tip.style.left=x+'px';tip.style.top=(e.clientY+14)+'px';});
  el.addEventListener('mouseleave',()=>tip.style.display='none');
});
document.querySelectorAll('.lang-pane').forEach(pane=>{
  const btns=pane.querySelectorAll('.filters button');
  btns.forEach(b=>b.addEventListener('click',()=>{
    btns.forEach(x=>x.setAttribute('aria-pressed','false'));b.setAttribute('aria-pressed','true');const c=b.dataset.cat;
    pane.querySelectorAll('table.detail tbody tr').forEach(r=>{r.style.display=(c==='*'||r.dataset.cat===c)?'':'none'});
  }));
});
function setLang(l){
  document.querySelectorAll('.lang-pane').forEach(p=>p.hidden=(p.lang!==l));
  document.querySelectorAll('.langs button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.lang===l?'true':'false'));
  document.documentElement.lang=l;
  const pane=document.querySelector('.lang-pane[lang="'+l+'"]'); if(pane) document.title=pane.dataset.title;
  try{localStorage.setItem('costovida-lang',l)}catch(e){}
}
document.querySelectorAll('.langs button').forEach(b=>b.addEventListener('click',()=>setLang(b.dataset.lang)));
(function(){let l=null;try{l=localStorage.getItem('costovida-lang')}catch(e){}
  const q=new URLSearchParams(location.search).get('lang');if(q)l=q;
  if(l&&document.querySelector('.lang-pane[lang="'+l+'"]'))setLang(l);})();
"""


def _esc(x) -> str:
    return html.escape("" if x is None or (isinstance(x, float) and math.isnan(x)) else str(x))


def _money(v, cur="USD", dec=2, lang="es") -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    sym = {"USD": "$", "CRC": "₡", "RUB": "₽"}.get(cur, "")
    s = f"{v:,.{dec}f}"
    if lang == "ru":  # формат: 1 234,56 ₽
        s = s.replace(",", "\u202f").replace(".", ",")
        return f"{s}\u00a0{sym}"
    return f"{sym}{s}" if cur in ("USD", "CRC") else f"{s} {sym}"


def _pct(v, dec=0, lang="es") -> str:
    s = f"{v:+.{dec}f}%"
    return s.replace(".", ",") if lang == "ru" else s


def _nice_max(v: float) -> float:
    if v <= 0:
        return 1
    exp = 10 ** math.floor(math.log10(v))
    for m in (1, 2, 2.5, 5, 10):
        if v <= m * exp:
            return m * exp
    return 10 * exp


def grouped_bars(summary: pd.DataFrame, lang: str = "es") -> str:
    """Barras horizontales agrupadas por categoría (USD/mes), CR vs Kazán."""
    data = summary[summary["categoria"] != "TOTAL"].reset_index(drop=True)
    label_w = 190 if lang == "ru" else 150
    right_pad, bar_h, gap, group_gap = 70, 12, 2, 18
    width = 760
    plot_w = width - label_w - right_pad
    vmax = _nice_max(float(max(data["cr_usd"].max(), data["ru_usd"].max())))
    group_h = bar_h * 2 + gap
    height = len(data) * (group_h + group_gap) + 30
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="{_esc(t("aria_cat", lang))}">']
    nt = 5 if (vmax / 5) == int(vmax / 5) else 4
    for i in range(nt + 1):
        x = label_w + plot_w * i / nt
        out.append(f'<line class="grid" x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{height-24}"/>')
        out.append(f'<text x="{x:.1f}" y="{height-8}" text-anchor="middle">{_money(vmax*i/nt, dec=0, lang=lang)}</text>')
    for i, r in data.iterrows():
        y0 = i * (group_h + group_gap) + 6
        cat = category_name(r.categoria, lang)
        out.append(f'<text x="{label_w-10}" y="{y0+group_h/2+4:.1f}" text-anchor="end">{_esc(cat)}</text>')
        for j, (key, cls, name) in enumerate((("cr_usd", "bar-cr", t("cr", lang)), ("ru_usd", "bar-ru", t("ru", lang)))):
            v = float(r[key])
            w = max(plot_w * v / vmax, 1)
            y = y0 + j * (bar_h + gap)
            tipt = (f"<b>{_esc(cat)}</b><br>{name}: {_money(v, lang=lang)} {t('per_month', lang)}"
                    f"<br>{t('n_products', lang, n=int(r.productos))}")
            out.append(f'<g class="m" data-tip="{_esc(tipt)}"><rect class="hit" x="{label_w}" y="{y-1}" width="{plot_w}" height="{bar_h+2}"/>'
                       f'<path class="{cls}" d="{_hbar(label_w, y, w, bar_h)}"/>'
                       f'<text class="val" x="{label_w+w+6:.1f}" y="{y+bar_h-2}">{_money(v, dec=0, lang=lang)}</text></g>')
    out.append(f'<line class="axis" x1="{label_w}" y1="0" x2="{label_w}" y2="{height-24}"/></svg>')
    return "".join(out)


def _hbar(x, y, w, h, r=4):
    """Barra horizontal con extremo de datos redondeado (derecha) y base recta."""
    r = min(r, w / 2, h / 2)
    return (f"M{x:.1f},{y:.1f}h{w-r:.1f}a{r},{r} 0 0 1 {r},{r}v{h-2*r:.1f}"
            f"a{r},{r} 0 0 1 -{r},{r}h-{w-r:.1f}z")


def _hbar_left(x, y, w, h, r=4):
    r = min(r, w / 2, h / 2)
    if w <= 0:
        return ""
    return (f"M{x+w:.1f},{y:.1f}h-{w-r:.1f}a{r},{r} 0 0 0 -{r},{r}v{h-2*r:.1f}"
            f"a{r},{r} 0 0 0 {r},{r}h{w-r:.1f}z")


def _div_lim(comp: pd.DataFrame) -> float:
    m = float(comp["dif_pct_kazan_vs_cr"].abs().max())
    return 100.0 if m <= 100 else (200.0 if m <= 200 else 300.0)


def diverging_bars(comp: pd.DataFrame, lang: str = "es") -> str:
    """% de diferencia por producto (Kazán vs CR). Negativo = más barato en Kazán."""
    d = comp.dropna(subset=["dif_pct_kazan_vs_cr"]).sort_values("dif_pct_kazan_vs_cr").reset_index(drop=True)
    label_w, pad, row_h, bar_h = 200, 60, 20, 12
    width = 770
    plot_w = width - label_w - pad * 2
    lim = _div_lim(d)
    zero = label_w + pad + plot_w / 2
    height = len(d) * row_h + 34
    sx = lambda v: plot_w * max(-lim, min(lim, v)) / (2 * lim)
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="{_esc(t("aria_div", lang))}">']
    step = 50 if lim <= 100 else 100
    for tk in range(-int(lim), int(lim) + 1, step):
        x = zero + sx(tk)
        out.append(f'<line class="grid" x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{height-24}"/>')
        out.append(f'<text x="{x:.1f}" y="{height-8}" text-anchor="middle">{_pct(tk, lang=lang)}</text>')
    for i, r in d.iterrows():
        y = i * row_h + 4
        v = float(r.dif_pct_kazan_vs_cr)
        w = abs(sx(v))
        cls = "bar-neg" if v < 0 else "bar-pos"
        x = zero - w if v < 0 else zero
        path = _hbar_left(x, y, w, bar_h) if v < 0 else _hbar(x, y, max(w, 1), bar_h)
        pname = product_name(r.id, r.producto, lang)
        tipt = (f"<b>{_esc(pname)}</b> ({t('per', lang, u=unit_name(r.unidad, lang))})"
                f"<br>{t('cr', lang)}: {_money(r.cr_precio_unit_usd, lang=lang)}"
                f"<br>{t('ru', lang)}: {_money(r.ru_precio_unit_usd, lang=lang)}"
                f"<br>{t('difference', lang)}: {_pct(v, lang=lang)}")
        lx = zero - w - 6 if v < 0 else zero + w + 6
        anchor = "end" if v < 0 else "start"
        clipped = "›" if abs(v) > lim else ""
        out.append(f'<g class="m" data-tip="{_esc(tipt)}"><rect class="hit" x="0" y="{y-3}" width="{width}" height="{row_h}"/>'
                   f'<text x="{label_w-10}" y="{y+bar_h-2}" text-anchor="end">{_esc(pname)}</text>'
                   f'<path class="{cls}" d="{path}"/>'
                   f'<text class="val" x="{lx:.1f}" y="{y+bar_h-2}" text-anchor="{anchor}">{_pct(v, lang=lang)}{clipped}</text></g>')
    out.append(f'<line class="axis" x1="{zero:.1f}" y1="0" x2="{zero:.1f}" y2="{height-24}"/></svg>')
    return "".join(out)


def render_body(tables: dict[str, pd.DataFrame], lang: str, visible: bool = True) -> str:
    """Todo el contenido del reporte en un idioma."""
    comp, summ, meta = tables["comparacion"], tables["resumen"], tables["meta"]
    m = dict(zip(meta["clave"], meta["valor"]))
    M = lambda v, cur="USD", dec=2: _money(v, cur, dec, lang)
    tot = summ[summ["categoria"] == "TOTAL"].iloc[0]
    diff = float(tot["dif_pct"])
    n_both = int(tot["productos"])
    dcomp = comp.dropna(subset=["dif_pct_kazan_vs_cr"])
    n_cheaper_ru = int((dcomp["dif_pct_kazan_vs_cr"] < 0).sum())
    store = _esc(m.get("tienda_ru_direccion", ""))
    vs_key = "kpi_vs_det_cheaper" if diff < 0 else "kpi_vs_det_dearer"

    kpis = f"""
<div class="kpis">
  <div class="kpi"><div class="lbl"><span class="sw" style="background:var(--cr)"></span>{t('cr_store', lang)}</div>
    <div class="val">{M(tot.cr_usd)}</div><div class="det">{t('kpi_det', lang, typ=M(tot.cr_tipico_usd))}</div></div>
  <div class="kpi"><div class="lbl"><span class="sw" style="background:var(--ru)"></span>{t('ru_store', lang)}</div>
    <div class="val">{M(tot.ru_usd)}</div><div class="det">{t('kpi_det', lang, typ=M(tot.ru_tipico_usd))}</div></div>
  <div class="kpi"><div class="lbl">{t('kpi_vs', lang)}</div>
    <div class="val">{_pct(diff, 1, lang)}</div><div class="det">{t(vs_key, lang, p=f'{abs(diff):.0f}', k=n_cheaper_ru, n=n_both)}</div></div>
  <div class="kpi"><div class="lbl">{t('fx', lang)}</div>
    <div class="val" style="font-size:20px">{M(float(m['usd_crc']), 'CRC')} · {M(float(m['usd_rub']), 'RUB')}</div>
    <div class="det">{t('per_usd', lang)} · {_esc(str(m.get('fx_fecha', ''))[:10])}</div></div>
</div>"""

    cats = list(dict.fromkeys(comp["categoria"]))
    filt = (f'<div class="filters" role="group" aria-label="{t("aria_filter", lang)}">'
            f'<button data-cat="*" aria-pressed="true">{t("all", lang)}</button>'
            + "".join(f'<button data-cat="{_esc(c)}" aria-pressed="false">{_esc(category_name(c, lang))}</button>' for c in cats)
            + "</div>")

    rows = []
    for _, r in comp.iterrows():
        def cell(key):
            cur = "CRC" if key == "cr" else "RUB"
            name = r[f"{key}_producto"]
            if not isinstance(name, str):
                return f'<td class="l">—<small>{t("no_match", lang)}</small></td><td>—</td><td>—</td>'
            url = r[f"{key}_url"]
            link = f'<a href="{_esc(url)}" target="_blank" rel="noopener">{_esc(name)}</a>' if url else _esc(name)
            return (f'<td class="l"><small>{link}</small></td>'
                    f'<td>{M(r[f"{key}_precio_unit_{cur}"], cur)}</td>'
                    f'<td><b>{M(r[f"{key}_precio_unit_usd"])}</b></td>')
        dp = r["dif_pct_kazan_vs_cr"]
        dps = "—" if pd.isna(dp) else _pct(dp, lang=lang)
        u = unit_name(r.unidad, lang)
        qty = f"{r.cantidad_mes:g}".replace(".", ",") if lang == "ru" else f"{r.cantidad_mes:g}"
        rows.append(f'<tr data-cat="{_esc(r.categoria)}"><td class="l">{_esc(product_name(r.id, r.producto, lang))}'
                    f'<small>{t("per", lang, u=u)} · {t("per_month_qty", lang, q=qty, u=u)}</small></td>'
                    f'{cell("cr")}{cell("ru")}<td>{dps}</td></tr>')
    table = f"""<div class="card" style="max-height:640px;overflow:auto"><table class="detail">
<thead><tr><th class="l">{t('th_product', lang)}</th><th class="l">{t('th_cr_pick', lang)}</th><th>{t('th_crc_unit', lang)}</th><th>USD</th>
<th class="l">{t('th_ru_pick', lang)}</th><th>{t('th_rub_unit', lang)}</th><th>USD</th><th>{t('th_vs', lang)}</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>"""

    sum_rows = "".join(
        f'<tr><td class="l">{"<b>" + category_name("TOTAL", lang) + "</b>" if r.categoria == "TOTAL" else _esc(category_name(r.categoria, lang))}</td>'
        f'<td>{int(r.productos)}</td><td>{M(r.cr_usd)}</td><td>{M(r.ru_usd)}</td><td>{_pct(r.dif_pct, 1, lang)}</td>'
        f'<td>{M(r.cr_tipico_usd)}</td><td>{M(r.ru_tipico_usd)}</td><td>{_pct(r.dif_pct_tipico, 1, lang)}</td></tr>'
        for r in summ.itertuples())
    sum_table = f"""<div class="card"><table><thead><tr><th class="l">{t('th_cat', lang)}</th><th>{t('th_prods', lang)}</th>
<th>{t('th_cr_eco', lang)}</th><th>{t('th_ru_eco', lang)}</th><th>{t('th_diff', lang)}</th>
<th>{t('th_cr_typ', lang)}</th><th>{t('th_ru_typ', lang)}</th><th>{t('th_diff', lang)}</th></tr></thead>
<tbody>{sum_rows}</tbody></table></div>"""

    missing_df = comp[comp["dif_pct_kazan_vs_cr"].isna()]
    missing = ", ".join(product_name(r.id, r.producto, lang) for r in missing_df.itertuples()) or t("none", lang)
    mode = t("mode_regular" if m.get("modo_precio") == "regular" else "mode_actual", lang)
    lim = f"{_div_lim(dcomp):.0f}"
    snaps = f"{_esc(m.get('snapshot_cr'))}, {_esc(m.get('snapshot_ru'))}"
    return f"""<section class="lang-pane" lang="{lang}" data-title="{_esc(t('title', lang))}"{'' if visible else ' hidden'}>
<h1>{t('title', lang)}</h1>
<p class="sub">{t('subtitle', lang, n=len(comp), store=store)}</p>
{kpis}
<h2>{t('h_cat', lang)}</h2>
<p class="note">{t('n_cat', lang)}</p>
<div class="card"><div class="legend"><span><span class="sw" style="background:var(--cr)"></span>{t('cr_leg', lang)}</span>
<span><span class="sw" style="background:var(--ru)"></span>{t('ru_leg', lang)}</span></div>{grouped_bars(summ, lang)}</div>
{sum_table}
<h2>{t('h_div', lang)}</h2>
<p class="note">{t('n_div', lang, lim=lim)}</p>
<div class="card"><div class="legend"><span><span class="sw" style="background:var(--neg)"></span>{t('cheaper_ru', lang)}</span>
<span><span class="sw" style="background:var(--pos)"></span>{t('dearer_ru', lang)}</span></div>{diverging_bars(comp, lang)}</div>
<h2>{t('h_detail', lang)}</h2>{filt}{table}
<h2>{t('h_method', lang)}</h2>
<p class="note">• {t('m_data', lang, dcr=_esc(m.get('fecha_cr')), dru=_esc(m.get('fecha_ru')), store=store, fxs=_esc(m.get('fx_fuente')), fxd=_esc(str(m.get('fx_fecha'))[:10]))}<br>
• {t('m_mode', lang, mode=f'<span class="pill">{_esc(mode)}</span>')}<br>
• {t('m_size', lang)}<br>
• {t('m_brands', lang)}<br>
• {t('m_missing', lang, x=_esc(missing))}<br>
• {t('m_scope', lang)}</p>
<footer>{t('footer', lang, d=datetime.now().strftime('%Y-%m-%d %H:%M'), s=snaps)}</footer>
</section>"""


def build_html(tables: dict[str, pd.DataFrame], langs=LANGS, default: str = "es") -> str:
    """
    langs: idiomas a incluir. Con más de uno se muestra un selector (ES · EN · RU)
    y la elección se recuerda en el navegador. También acepta ?lang=en en la URL.
    """
    langs = [l for l in langs if l in LANGS] or ["es"]
    default = default if default in langs else langs[0]
    bodies = [render_body(tables, l, visible=(l == default)) for l in langs]
    switch = ""
    if len(langs) > 1:
        switch = ('<div class="topbar"><div class="langs" role="group" aria-label="Idioma · Language · Язык">'
                  + "".join(f'<button data-lang="{l}" aria-pressed="{"true" if l == default else "false"}" lang="{l}">{LANG_LABELS[l]}</button>' for l in langs)
                  + "</div></div>")
    return f"""<!doctype html><html lang="{default}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t('title', default)}</title><style>{CSS}</style></head><body><main>
{switch}{''.join(bodies)}
</main><div id="tip" role="tooltip"></div><script>{JS}</script></body></html>"""


def write_report(tables: dict[str, pd.DataFrame], path: Path, langs=LANGS, default: str = "es") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_html(tables, langs, default), encoding="utf-8")
    return path
