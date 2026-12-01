# Costo de vida: Costa Rica vs Kazán (Rusia)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/TU_USUARIO/costo-vida-cr-kazan/blob/main/notebooks/colab_costo_vida.ipynb)

**Español** · [English](README.en.md) · [Русский](README.ru.md)

Proyecto en Python que compara el costo de una canasta de supermercado en
**Costa Rica (MaxiPalí, en colones – CRC)** y **Kazán, Rusia (Magnit, en rublos – RUB)**,
extrayendo los precios en moneda local y convirtiéndolos a **dólares (USD)**.

## Resultado de ejemplo (18-oct-2026)

Datos reales descargados el 18-oct-2026, con 1 USD = ₡454.24 = 83.21 ₽. Son
44 productos comparables y la canasta mensual corresponde a 1 adulto:

| | Costa Rica | Kazán | Diferencia |
|---|---|---|---|
| Canasta económica (precio actual) | $170.48 | $118.76 | Kazán −30 % |
| Canasta típica (mediana) | $221.07 | $148.30 | Kazán −33 % |
| Canasta económica (sin promociones) | $175.13 | $129.42 | Kazán −26 % |

Lo más barato en Kazán: verduras, harina, pan, lácteos y bebidas. Lo más caro en
Kazán: banano, cítricos, café, champú y cloro (productos importados o de marca).
Con los precios de hoy, las dos canastas costarían lo mismo si el dólar
valiera unos **58 ₽** (hoy vale 83 ₽). Por eso el resultado depende mucho del tipo de cambio.

## Automatización y panel en línea

Cada lunes, GitHub Actions ejecuta `python main.py update`: descarga los precios y el tipo de cambio,
valida los datos, agrega una fila al **historial** (`data/history/`) y regenera el **panel** (`docs/`).
El resultado se publica solo, sin tocar nada.

**Panel:** `https://TU_USUARIO.github.io/costo-vida-cr-kazan/` (trilingüe: ES / EN / RU)

![Costo mensual de la canasta](docs/img/canasta_es.svg)
![Costo por categoría](docs/img/categorias_es.svg)

### Puesta en marcha (una sola vez)

1. Sube el proyecto a GitHub y reemplaza `TU_USUARIO` en los README.
2. **Settings → Pages →** *Deploy from a branch* → rama `main`, carpeta `/docs`.
3. **Settings → Actions → General → Workflow permissions →** *Read and write permissions*.
4. **Actions → update-data → Run workflow** para la primera corrida; después sigue solo cada lunes.

### Qué se guarda

| Archivo | Contenido |
|---|---|
| `data/history/serie.csv` | una fila por fecha y modo de precio: totales en USD y en moneda local, tipo de cambio, tienda |
| `data/history/categorias.csv` | costo por categoría en cada fecha |
| `data/history/productos.csv` | precio unitario de cada producto (moneda local y USD) y qué producto fue el elegido |

El historial son archivos CSV pequeños que se versionan en git (el repositorio es la base de datos).
Los datos crudos de cada corrida (`data/raw/*.json`) y los Excel quedan como *artifact* de la ejecución
durante 90 días y **no** se suben al repositorio, para que no crezca. Si ejecutas dos veces el mismo día,
la fecha se reemplaza (no se duplica). `python main.py import-history` reconstruye el historial desde `data/raw/`.

### Control de calidad (la serie nunca se contamina)

`update` se detiene con error, y **no modifica el historial**, si:

- una tienda devuelve resultados para menos del 70 % de los productos (bloqueo del sitio o cambio de API);
- no se consigue el tipo de cambio en línea (nunca usa el valor de respaldo manual);
- los datos de CR y Kazán o el tipo de cambio están desfasados más de 36 h entre sí, o tienen más de 48 h.

Cuando una corrida falla, GitHub te avisa por correo y la pestaña Actions muestra el motivo.

### Si Magnit bloquea los servidores de GitHub

Los servidores de GitHub están en EE. UU. y algunos sitios rusos rechazan esas IP. Opciones, de más a menos sencilla:

1. **Runner propio:** en **Settings → Actions → Runners** registra tu computadora como *self-hosted runner*
   y crea la variable de repositorio `RUNNER_LABEL` con el valor `self-hosted`. El flujo seguirá siendo el mismo,
   pero se ejecutará desde tu IP (la computadora debe estar encendida el lunes).
2. **Ejecución local programada:** `python main.py update` y luego
   `git add data/history docs && git commit -m "datos" && git push`, programado con `cron` (Linux/Mac)
   o el Programador de tareas (Windows).

### Cómo leer la serie

- Los gráficos de evolución usan los productos presentes en **todas** las mediciones, para que la canasta sea comparable.
- «Canasta económica» toma el producto más barato por unidad. Si en una semana cambia la marca o el tamaño más barato,
  el precio cambia sin que haya inflación. El panel marca esos casos con `*` en la tabla de mayores cambios.
- El gráfico de **índice** separa dos efectos: los precios en tienda (en colones y en rublos) y el tipo de cambio.
  Muchas veces la diferencia en dólares se mueve más por el tipo de cambio que por los precios.
- Una medición semanal es suficiente para ver tendencias; no sirve para comparar días sueltos.

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
playwright install chromium       # opcional: solo si Magnit bloquea requests, o para MegaMarket
```

## Uso

```bash
python main.py all                     # descarga precios + tipo de cambio + análisis + reporte
python main.py scrape                  # solo precios (MaxiPalí y Magnit)
python main.py fx                      # solo tipo de cambio del día
python main.py analyze                 # usa los snapshots más recientes de data/raw/
python main.py analyze --precio regular          # sin promociones
python main.py analyze --lang en                 # reporte trilingüe que abre en inglés
python main.py analyze --split-langs             # además, un HTML por idioma (_es, _en, _ru)
python main.py scrape --only arroz leche         # probar con pocos productos
python main.py scrape --magnit-store 161927      # elegir otra tienda Magnit
python main.py update                  # corrida completa para automatizar: descarga + historial + panel
python main.py dashboard               # regenera el panel desde el historial
python -m pytest -q                    # pruebas
```

Salidas en `output/`:

- `reporte_<fecha>_<modo>.html`: reporte interactivo con KPIs, gráficos y tabla filtrable,
  en **español, inglés y ruso** (selector arriba a la derecha; también acepta `?lang=en` o `?lang=ru` en la URL)
- `costo_vida_<fecha>_<modo>.xlsx`: hojas Resumen, Comparación, Candidatos y Metadatos
- `comparacion_*.csv`, `resumen_*.csv`, `detalle_*.csv`

El notebook `notebooks/analisis_costo_vida.ipynb` tiene el análisis paso a paso:
auditoría de candidatos, precio actual vs regular y sensibilidad al tipo de cambio.

## Cómo funciona

```
basket.py ──► scrapers/ ──► data/raw/*.json ──► matcher.py ──► analysis.py ──► export.py / report.py
(45 productos)  MaxiPalí (API VTEX)      snapshots    regex + tamaño     USD + canasta     Excel, CSV, HTML
                Magnit   (API web)                    + precio/unidad
fx.py ──► data/raw/fx_*.json  (open.er-api.com, verificación con el Banco Central de Rusia)
```

1. **Canasta** (`src/costovida/basket.py`): 45 productos en 8 categorías. Para
   cada uno se define el término de búsqueda en español y en ruso, las regex que
   el nombre debe incluir o excluir, la unidad base (kg, L o unidad) y el consumo
   mensual de 1 adulto. **Edítala libremente**; es el corazón del análisis.
2. **Scrapers**:
   - **MaxiPalí**: API pública VTEX `/api/catalog_system/pub/products/search`. Los productos
     "precio indicado por kilo" vienen con `measurementUnit = kg`.
   - **Magnit**: `POST /webgate/v2/goods/search` con el código de una tienda de Kazán. La
     tienda se elige automáticamente con `/webgate/shops/v1/shop_by_point`; por defecto es
     la 161927, ул. Карима Тинчурина 9. Los precios vienen en kopeks y los productos por
     peso traen su precio por kg.
3. **Emparejamiento** (`matcher.py`): filtra los resultados con las regex y extrae el
   tamaño del nombre (`"4 x 100 g"`, `"930мл"`, `"10шт"`, `"12 Pack - 600 ml"`…).
   Luego calcula el precio por unidad base y descarta errores evidentes del catálogo
   (por ejemplo, "200L" en lugar de 200 ml).
   - **Canasta económica**: el producto más barato por unidad.
   - **Canasta típica**: la mediana de los candidatos válidos.
4. **Conversión**: precio local ÷ tasa del día (USD), guardada junto a los datos para
   que el análisis sea reproducible.

## Sobre MegaMarket

`megamarket.ru` **bloquea todas las conexiones desde fuera de Rusia**, incluso
desde un navegador normal (lo verifiqué el 18-oct-2026 desde Costa Rica). Por eso
la tienda rusa principal es **Magnit**, una de las cadenas más grandes en Kazán.
Incluyo `scrapers/megamarket.py` como **módulo experimental, sin probar**: usa
Playwright, necesita una IP rusa (VPN o `--proxy`) y elegir la dirección en Kazán
la primera vez:

```bash
python main.py scrape --stores megamarket --headful --proxy socks5://host:puerto
python main.py analyze --ru-store megamarket
```

## Limitaciones

- No son productos idénticos: marcas y calidades difieren (por ejemplo, Coca-Cola
  en CR y una cola local en Rusia). Se compara la opción más barata que cumple la
  descripción.
- Muchas promociones de Magnit son "По карте" (con tarjeta de fidelidad). Usa
  `--precio regular` para compararlas sin descuento.
- El tamaño se extrae del nombre del producto. Revisa la hoja *Candidatos* del
  Excel y ajusta las regex si algo no cuadra.
- Mide solo compras de supermercado. No incluye vivienda, transporte, salud ni
  salarios.
- En el snapshot de ejemplo falta el **repollo** en Costa Rica: el blanco estaba
  agotado y solo había morado.
- Los snapshots de ejemplo están **pre-filtrados**: guardan los candidatos más
  baratos de cada producto. Un `scrape` nuevo guarda todos los resultados.
- Usa los scrapers con moderación (hay una pausa entre peticiones) y respeta los
  términos de uso de cada sitio.
