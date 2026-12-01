"""Textos del reporte en español, inglés y ruso."""
from __future__ import annotations

LANGS = ("es", "en", "ru")
LANG_LABELS = {"es": "Español", "en": "English", "ru": "Русский"}

# Nombres de productos de la canasta: id -> (en, ru). El español está en basket.py.
PRODUCTS = {
    "arroz": ("White rice", "Рис белый"),
    "frijol": ("Beans (dry)", "Фасоль"),
    "azucar": ("White sugar", "Сахар белый"),
    "sal": ("Table salt", "Соль поваренная"),
    "harina": ("Wheat flour", "Мука пшеничная"),
    "aceite": ("Vegetable oil", "Растительное масло"),
    "pasta": ("Pasta (spaghetti)", "Макароны (спагетти)"),
    "avena": ("Rolled oats", "Овсяные хлопья"),
    "cafe": ("Ground coffee", "Кофе молотый"),
    "atun": ("Canned tuna", "Тунец консервированный"),
    "ketchup": ("Ketchup", "Кетчуп"),
    "mayonesa": ("Mayonnaise", "Майонез"),
    "lentejas": ("Lentils", "Чечевица"),
    "leche": ("Whole milk", "Молоко цельное"),
    "huevos": ("Chicken eggs", "Яйца куриные"),
    "queso": ("Mozzarella cheese", "Сыр моцарелла"),
    "mantequilla": ("Butter", "Сливочное масло"),
    "yogurt": ("Yogurt", "Йогурт"),
    "crema_acida": ("Sour cream", "Сметана"),
    "pollo_pechuga": ("Chicken breast", "Куриная грудка"),
    "carne_molida": ("Ground beef", "Говяжий фарш"),
    "salchichas": ("Sausages (hot dogs)", "Сосиски"),
    "jamon": ("Ham (sliced)", "Ветчина"),
    "pan": ("White sliced bread", "Белый хлеб"),
    "banano": ("Bananas", "Бананы"),
    "manzana": ("Apples", "Яблоки"),
    "papa": ("Potatoes", "Картофель"),
    "tomate": ("Tomatoes", "Помидоры"),
    "cebolla": ("Onions", "Лук репчатый"),
    "zanahoria": ("Carrots", "Морковь"),
    "limon": ("Lemons / limes", "Лимоны"),
    "repollo": ("Cabbage", "Капуста белокочанная"),
    "naranja": ("Oranges", "Апельсины"),
    "agua": ("Bottled water", "Питьевая вода"),
    "cola": ("Cola soft drink", "Кола"),
    "jugo_naranja": ("Orange juice", "Апельсиновый сок"),
    "cerveza": ("Beer", "Пиво"),
    "detergente": ("Laundry powder", "Стиральный порошок"),
    "lavaplatos": ("Dish soap", "Средство для посуды"),
    "cloro": ("Bleach", "Отбеливатель (белизна)"),
    "papel_higienico": ("Toilet paper", "Туалетная бумага"),
    "pasta_dental": ("Toothpaste", "Зубная паста"),
    "jabon": ("Bar soap", "Мыло туалетное"),
    "champu": ("Shampoo", "Шампунь"),
    "desodorante": ("Deodorant", "Дезодорант"),
}

CATEGORIES = {
    "Abarrotes": ("Pantry staples", "Бакалея"),
    "Lácteos y huevos": ("Dairy & eggs", "Молочные продукты и яйца"),
    "Carnes y embutidos": ("Meat & cold cuts", "Мясо и колбасы"),
    "Panadería": ("Bakery", "Хлеб"),
    "Frutas y verduras": ("Fruit & vegetables", "Фрукты и овощи"),
    "Bebidas": ("Beverages", "Напитки"),
    "Limpieza": ("Household cleaning", "Бытовая химия"),
    "Higiene personal": ("Personal care", "Личная гигиена"),
    "TOTAL": ("TOTAL", "ИТОГО"),
}

UNITS = {
    "es": {"kg": "kg", "L": "L", "unidad": "unidad"},
    "en": {"kg": "kg", "L": "L", "unidad": "unit"},
    "ru": {"kg": "кг", "L": "л", "unidad": "шт."},
}

T = {
    "title": {"es": "Costo de vida: Costa Rica vs Kazán", "en": "Cost of living: Costa Rica vs Kazan",
              "ru": "Стоимость жизни: Коста-Рика и Казань"},
    "subtitle": {
        "es": "Canasta de {n} productos de supermercado, precios en moneda local convertidos a USD. MaxiPalí (Costa Rica, CRC) vs Magnit (Kazán, RUB, tienda {store}).",
        "en": "A basket of {n} supermarket products, local-currency prices converted to USD. MaxiPalí (Costa Rica, CRC) vs Magnit (Kazan, RUB, store at {store}).",
        "ru": "Корзина из {n} товаров из супермаркета; цены в местной валюте пересчитаны в доллары США. MaxiPalí (Коста-Рика, колоны) и «Магнит» (Казань, рубли, магазин: {store}).",
    },
    "cr_store": {"es": "Costa Rica · MaxiPalí", "en": "Costa Rica · MaxiPalí", "ru": "Коста-Рика · MaxiPalí"},
    "ru_store": {"es": "Kazán · Magnit", "en": "Kazan · Magnit", "ru": "Казань · «Магнит»"},
    "kpi_det": {"es": "canasta mensual económica (1 adulto) · típica {typ}",
                "en": "monthly budget basket (1 adult) · typical {typ}",
                "ru": "эконом-корзина на месяц (1 взрослый) · типичная {typ}"},
    "kpi_vs": {"es": "Kazán vs Costa Rica", "en": "Kazan vs Costa Rica", "ru": "Казань vs Коста-Рика"},
    "kpi_vs_det_cheaper": {"es": "Kazán es {p}% más barato · {k} de {n} productos más baratos en Kazán",
                           "en": "Kazan is {p}% cheaper · {k} of {n} products cheaper in Kazan",
                           "ru": "В Казани на {p}% дешевле · {k} из {n} товаров дешевле в Казани"},
    "kpi_vs_det_dearer": {"es": "Kazán es {p}% más caro · {k} de {n} productos más baratos en Kazán",
                          "en": "Kazan is {p}% more expensive · {k} of {n} products cheaper in Kazan",
                          "ru": "В Казани на {p}% дороже · {k} из {n} товаров дешевле в Казани"},
    "fx": {"es": "Tipo de cambio", "en": "Exchange rate", "ru": "Курс валют"},
    "per_usd": {"es": "por 1 USD", "en": "per 1 USD", "ru": "за 1 доллар США"},
    "h_cat": {"es": "Costo mensual por categoría", "en": "Monthly cost by category", "ru": "Расходы за месяц по категориям"},
    "n_cat": {
        "es": "Consumo estimado de 1 adulto por mes. «Económica» = producto más barato por unidad que cumple el criterio; «típica» = mediana de los candidatos válidos.",
        "en": "Estimated monthly consumption of 1 adult. “Budget” = cheapest product per unit that meets the criteria; “typical” = median of the valid candidates.",
        "ru": "Примерное потребление одного взрослого за месяц. «Эконом» — самый дешёвый товар за единицу, подходящий под описание; «типичная» — медиана подходящих товаров.",
    },
    "cr_leg": {"es": "Costa Rica (MaxiPalí)", "en": "Costa Rica (MaxiPalí)", "ru": "Коста-Рика (MaxiPalí)"},
    "ru_leg": {"es": "Kazán (Magnit)", "en": "Kazan (Magnit)", "ru": "Казань («Магнит»)"},
    "cr": {"es": "Costa Rica", "en": "Costa Rica", "ru": "Коста-Рика"},
    "ru": {"es": "Kazán", "en": "Kazan", "ru": "Казань"},
    "per_month": {"es": "/ mes", "en": "/ month", "ru": "/ мес."},
    "n_products": {"es": "{n} productos", "en": "{n} products", "ru": "товаров: {n}"},
    "aria_cat": {"es": "Costo mensual por categoría en USD", "en": "Monthly cost by category in USD",
                 "ru": "Расходы за месяц по категориям, USD"},
    "th_cat": {"es": "Categoría", "en": "Category", "ru": "Категория"},
    "th_prods": {"es": "Productos", "en": "Products", "ru": "Товаров"},
    "th_cr_eco": {"es": "CR económica", "en": "CR budget", "ru": "КР эконом"},
    "th_ru_eco": {"es": "Kazán económica", "en": "Kazan budget", "ru": "Казань эконом"},
    "th_cr_typ": {"es": "CR típica", "en": "CR typical", "ru": "КР типичная"},
    "th_ru_typ": {"es": "Kazán típica", "en": "Kazan typical", "ru": "Казань типичная"},
    "th_diff": {"es": "Dif.", "en": "Diff.", "ru": "Разн."},
    "h_div": {"es": "Diferencia de precio por producto", "en": "Price difference by product", "ru": "Разница в цене по товарам"},
    "n_div": {
        "es": "Precio por unidad base (kg, L o unidad) en USD. Azul = más barato en Kazán; rojo = más caro en Kazán. Escala hasta ±{lim}%; valores mayores se recortan (›).",
        "en": "Price per base unit (kg, L or unit) in USD. Blue = cheaper in Kazan; red = more expensive in Kazan. Scale up to ±{lim}%; larger values are clipped (›).",
        "ru": "Цена за базовую единицу (кг, л или шт.) в долларах. Синий — дешевле в Казани, красный — дороже в Казани. Шкала до ±{lim}%, большие значения обрезаны (›).",
    },
    "cheaper_ru": {"es": "Más barato en Kazán", "en": "Cheaper in Kazan", "ru": "Дешевле в Казани"},
    "dearer_ru": {"es": "Más caro en Kazán", "en": "More expensive in Kazan", "ru": "Дороже в Казани"},
    "aria_div": {"es": "Diferencia de precio por producto", "en": "Price difference by product", "ru": "Разница в цене по товарам"},
    "per": {"es": "por {u}", "en": "per {u}", "ru": "за {u}"},
    "difference": {"es": "Diferencia", "en": "Difference", "ru": "Разница"},
    "h_detail": {"es": "Detalle por producto", "en": "Product details", "ru": "Подробно по товарам"},
    "all": {"es": "Todas", "en": "All", "ru": "Все"},
    "aria_filter": {"es": "Filtrar por categoría", "en": "Filter by category", "ru": "Фильтр по категории"},
    "th_product": {"es": "Producto", "en": "Product", "ru": "Товар"},
    "th_cr_pick": {"es": "MaxiPalí (producto elegido)", "en": "MaxiPalí (selected product)", "ru": "MaxiPalí (выбранный товар)"},
    "th_ru_pick": {"es": "Magnit Kazán (producto elegido)", "en": "Magnit Kazan (selected product)", "ru": "«Магнит» Казань (выбранный товар)"},
    "th_crc_unit": {"es": "₡ / unidad", "en": "₡ / unit", "ru": "₡ / ед."},
    "th_rub_unit": {"es": "₽ / unidad", "en": "₽ / unit", "ru": "₽ / ед."},
    "th_vs": {"es": "Kazán vs CR", "en": "Kazan vs CR", "ru": "Казань vs КР"},
    "no_match": {"es": "sin coincidencia", "en": "no match", "ru": "нет совпадения"},
    "per_month_qty": {"es": "{q} {u}/mes", "en": "{q} {u}/month", "ru": "{q} {u}/мес."},
    "h_method": {"es": "Metodología y limitaciones", "en": "Methodology and limitations", "ru": "Методика и ограничения"},
    "m_data": {
        "es": "Datos: MaxiPalí ({dcr}) vía API VTEX; Magnit ({dru}) vía su API web, tienda {store}. Tipo de cambio: {fxs} ({fxd}).",
        "en": "Data: MaxiPalí ({dcr}) via the VTEX API; Magnit ({dru}) via its web API, store at {store}. Exchange rate: {fxs} ({fxd}).",
        "ru": "Данные: MaxiPalí ({dcr}) через API VTEX; «Магнит» ({dru}) через веб-API, магазин: {store}. Курс: {fxs} ({fxd}).",
    },
    "m_mode": {
        "es": "Modo de precio: {mode} (incluye promociones; en Magnit muchas requieren su tarjeta de fidelidad). Usa <code>--precio regular</code> para comparar sin promociones.",
        "en": "Price mode: {mode} (includes promotions; many Magnit promotions require its loyalty card). Use <code>--precio regular</code> to compare without promotions.",
        "ru": "Режим цен: {mode} (с учётом акций; многие акции «Магнита» действуют только по карте лояльности). Для сравнения без акций используйте <code>--precio regular</code>.",
    },
    "mode_actual": {"es": "actual", "en": "current", "ru": "текущие"},
    "mode_regular": {"es": "regular", "en": "regular", "ru": "без скидок"},
    "m_size": {
        "es": "El tamaño del empaque se extrae del nombre del producto; los productos por peso usan el precio por kg de la tienda. Densidad ≈ 1 para convertir ml↔g.",
        "en": "Package size is parsed from the product name; products sold by weight use the store's price per kg. Density ≈ 1 when converting ml↔g.",
        "ru": "Объём упаковки определяется по названию товара; для весовых товаров берётся цена магазина за кг. При пересчёте мл↔г плотность принята ≈ 1.",
    },
    "m_brands": {
        "es": "Las marcas y calidades no son idénticas entre países (p. ej. cola local vs Coca-Cola). Se compara la opción más barata disponible para cada necesidad.",
        "en": "Brands and quality differ between countries (e.g. a local cola vs Coca-Cola). The comparison uses the cheapest option available for each need.",
        "ru": "Бренды и качество в разных странах отличаются (например, местная кола и Coca-Cola). Сравнивается самый дешёвый доступный вариант для каждой позиции.",
    },
    "m_missing": {"es": "Sin dato comparable: {x}.", "en": "No comparable data: {x}.", "ru": "Нет данных для сравнения: {x}."},
    "none": {"es": "ninguno", "en": "none", "ru": "нет"},
    "m_scope": {
        "es": "La canasta no incluye vivienda, transporte, salud ni salarios; mide solo el costo de compras de supermercado.",
        "en": "The basket excludes housing, transport, healthcare and wages; it only measures the cost of supermarket shopping.",
        "ru": "Корзина не включает жильё, транспорт, медицину и зарплаты — только покупки в супермаркете.",
    },
    "footer": {"es": "Generado el {d} con costovida · snapshots: {s}", "en": "Generated on {d} with costovida · snapshots: {s}",
               "ru": "Сформировано {d} с помощью costovida · снимки данных: {s}"},
    "lang_label": {"es": "Idioma", "en": "Language", "ru": "Язык"},
}


def t(key: str, lang: str, **kw) -> str:
    s = T[key][lang]
    return s.format(**kw) if kw else s


def product_name(item_id: str, es_name: str, lang: str) -> str:
    if lang == "es" or item_id not in PRODUCTS:
        return es_name
    return PRODUCTS[item_id][0 if lang == "en" else 1]


def category_name(cat: str, lang: str) -> str:
    if lang == "es" or cat not in CATEGORIES:
        return cat
    return CATEGORIES[cat][0 if lang == "en" else 1]


def unit_name(unit: str, lang: str) -> str:
    return UNITS[lang].get(unit, unit)
