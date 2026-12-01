"""
Canasta amplia de productos comparables entre Costa Rica (MaxiPalí) y Kazán (Magnit).

Cada producto define:
  - unidad_base: unidad en la que se compara el precio ("kg", "L", "unidad")
  - cantidad_mes: consumo mensual estimado para 1 adulto (en unidad_base),
    usado para ponderar el costo total de la canasta.
  - cr / ru: cómo buscarlo en cada tienda:
        term      -> texto de búsqueda en la tienda
        include   -> regex que DEBE aparecer en el nombre (normalizado, sin tildes, minúsculas)
        exclude   -> regex que NO debe aparecer en el nombre
        category  -> (solo MaxiPalí) regex que debe aparecer en la categoría VTEX
  - peso_unidad_kg: peso aproximado de 1 unidad para frutas/verduras que se venden
    "por unidad" (permite convertir a precio por kg).

Las regex se evalúan contra el nombre normalizado (ver units.normalize).
Ajusta libremente esta lista: es el corazón del análisis.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class StoreQuery:
    term: str
    include: str = ""
    exclude: str = ""
    category: str = ""


@dataclass(frozen=True)
class BasketItem:
    id: str
    nombre: str
    categoria: str
    unidad_base: str          # "kg" | "L" | "unidad"
    cantidad_mes: float
    cr: StoreQuery
    ru: StoreQuery
    peso_unidad_kg: float | None = None
    notas: str = ""


Q = StoreQuery
B = BasketItem

# Exclusiones genéricas útiles
_NO_KIDS_ES = r"bebe|infantil|nino"
_NO_KIDS_RU = r"детск|для детей|с \d+ мес"

BASKET: list[BasketItem] = [
    # ------------------------------------------------------------ Abarrotes
    B("arroz", "Arroz blanco", "Abarrotes", "kg", 3.0,
      cr=Q("arroz", include=r"^arroz", exclude=r"integral|precocid|sabor|con |jazmin|basmati|parboil|arborio|pollo|leche|cereal", category=r"/arroz/"),
      ru=Q("рис", include=r"^рис( |$)", exclude=r"плов|бур|дик|черн|красный рис|рис красн|пропар|пак\*|пакет|лапш|хлоп|мук|басмати|жасмин|суши|бессмерт|ассорти|смесь|чипс|отруб|молоко|напиток|хлебц|пирожн")),
    B("frijol", "Frijoles (secos)", "Abarrotes", "kg", 1.5,
      cr=Q("frijol", include=r"^frijol", exclude=r"molid|precoc|lata|refrito|sopa|listo|cocid|instant", category=r"frijol"),
      ru=Q("фасоль", include=r"^фасоль", exclude=r"натуральн|с овощ|консерв|томат|соус|стручк|ж/б|замор|в собств|салат|печен|гарнир")),
    B("azucar", "Azúcar blanca", "Abarrotes", "kg", 1.5,
      cr=Q("azucar", include=r"^azucar", exclude=r"moren|glass|stevia|light|sustitut|splenda|sucralosa|tapa de dulce|mascabado|cubos|organic|crudo|sin refinar", category=r"azucar"),
      ru=Q("сахар песок", include=r"^сахар", exclude=r"тростник|пудр|ванил|кусков|рафинад|заменит|леденц|коричнев|фрукт|вата")),
    B("sal", "Sal de mesa", "Abarrotes", "kg", 0.25,
      cr=Q("sal", include=r"^sal\b", exclude=r"marina gruesa|rosada|himalaya|ajo|apio|cebolla|condimento|light|baja|salsa|salchich|gruesa|grano|parrill", category=r"sal"),
      ru=Q("соль", include=r"^соль", exclude=r"адыгейск|морск|гимала|розов|специ|с травами|для ванн|чесноч|крупн|копчен|черн|нитрит|для засолки")),
    B("harina", "Harina de trigo", "Abarrotes", "kg", 0.5,
      cr=Q("harina de trigo", include=r"^harina.*trigo", exclude=r"integral|reposter|pancake|tortill|preparad|sin gluten|leudante|maiz|empaniz", category=r"harina"),
      ru=Q("мука пшеничная", include=r"^мука.*пшенич", exclude=r"цельнозерн|блин|смесь|оладь|для пицц|обойн|высококачеств.*тесто|рисов")),
    B("aceite", "Aceite vegetal", "Abarrotes", "L", 1.0,
      cr=Q("aceite vegetal", include=r"^aceite", exclude=r"oliva|coco|aguacate|spray|ajonjoli|sesamo|motor|bebe|cuerpo|pelo|cabello|aromat|esencial|almendra|linaza|trufa|ricino|mineral|maquin", category=r"aceite"),
      ru=Q("масло подсолнечное", include=r"^масло.*подсолнеч", exclude=r"сливоч|оливк|спрей|кукуруз|льнян|для жарки во фритюр|нерафинир")),
    B("pasta", "Pasta (espagueti)", "Abarrotes", "kg", 1.0,
      cr=Q("spaghetti", include=r"spag+h?et+i|espague", exclude=r"salsa|integral|sin gluten|lata|sopa|instant|arroz|verdura|proteina|garbanzo", category=r"pasta"),
      ru=Q("спагетти", include=r"спагетти", exclude=r"соус|цельнозерн|без глют|рисов|гречнев|быстр|готов|кукуруз|чечевиц|нут|бобов|фунчоз|лапша")),
    B("avena", "Avena en hojuelas", "Abarrotes", "kg", 0.5,
      cr=Q("avena", include=r"^avena", exclude=r"sabor|instantanea con|bebida|leche|galleta|granola|barra|fresa|canela|manzana|chocolate|vainilla|liquid|banano|miel|coco|salvado", category=r"avena|cereal"),
      ru=Q("хлопья овсяные", include=r"овсян.*хлопь|хлопь.*овсян|геркулес", exclude=r"с добавк|с фрукт|ягод|клубни|малин|яблок|банан|шоколад|молоко|печень|батончик|каша.*порц|быстр.*пакет|мюсли|гранол|отруб|смесь|изюм|мед")),
    B("cafe", "Café molido", "Abarrotes", "kg", 0.4,
      cr=Q("cafe molido", include=r"^cafe", exclude=r"instant|soluble|capsul|grano|descafein|frio|bebida|crema|leche|cacao|cappu|mocca|latte|azucar|dolce|nespresso|k-cup|pods|chocolate", category=r"cafe"),
      ru=Q("кофе молотый", include=r"^кофе.*молот", exclude=r"раствор|капсул|зерн|без кофеин|напиток|3 в 1|3в1|дрип|в чашк")),
    B("atun", "Atún en lata", "Abarrotes", "kg", 0.5,
      cr=Q("atun", include=r"^atun", exclude=r"ensalada|pasta|galleta|con vegetales|picante|chipotle|mayones|desmenuzado con|maiz|frijol|arroz|alimento|gato|perro|pate", category=r"atun|enlatad|conserva"),
      ru=Q("тунец", include=r"^тунец", exclude=r"салат|паштет|корм|кошек|собак|замор|филе.*охл|стейк|суши|с овощ|с фасол|с кукуруз|копчен|в соусе")),
    B("ketchup", "Salsa de tomate (ketchup)", "Abarrotes", "kg", 0.25,
      cr=Q("salsa de tomate", include=r"^salsa de tomate|ketchup", exclude=r"pasta|picante|chile|bbq|italiana|pizza|natural|con hongos|albahaca|cebolla|ajo|condimentada|tamarindo|light", category=r"salsa|aderezo|ketchup"),
      ru=Q("кетчуп томатный", include=r"^кетчуп", exclude=r"остр|чили|шашлык|барбекю|чеснок|лечо|сладкий перец|халапен|без сахара|детск|кари|хрен")),
    B("mayonesa", "Mayonesa", "Abarrotes", "kg", 0.25,
      cr=Q("mayonesa", include=r"^mayonesa", exclude=r"light|ligera|chipotle|ajo|limon|aguacate|picante|vegana|sriracha|olivo|ranch|wasabi", category=r"mayonesa"),
      ru=Q("майонез", include=r"^майонез", exclude=r"соус|легк|лайт|постн|перепел|оливк|чеснок|чили|васаби|трюфел|веган|детск|сыр|горчиц")),
    B("lentejas", "Lentejas", "Abarrotes", "kg", 0.5,
      cr=Q("lentejas", include=r"^lenteja", exclude=r"lata|sopa|precoc|lista|cocid|con |pasta|harina|snack|crema", category=r"lenteja|frijol|grano|semilla"),
      ru=Q("чечевица", include=r"^чечевиц", exclude=r"консерв|суп|пюре|паста|макарон|чипс|снек|хлебц|готов|в пакет|замор|рагу|смесь")),

    # ------------------------------------------------------------ Lácteos y huevos
    B("leche", "Leche entera", "Lácteos y huevos", "L", 8.0,
      cr=Q("leche entera", include=r"^leche", exclude=r"polvo|condensad|evaporad|deslactos|descremad|semi|light|chocolate|fresa|vainilla|almendra|soya|coco|avena|arroz|cabra|bebe|infant|formula|crecimiento|cafe|ultra|delactos|sin lactosa|0%|1%|2%|proteina|batido|saborizad|semidescremad|dulce", category=r"leche"),
      ru=Q("молоко;молоко пастеризованное", include=r"^молоко", exclude=r"сгущ|кокос|соев|овсян|миндал|рисов|детск|сух|коктейл|шоколад|банан|клубн|топлен|безлактоз|козь|кешью|фундук|напиток|1[.,]5%|2[.,]5%|0[.,]5%|1%|сыворот|кисломол|продукт|сливк|для капучино")),
    B("huevos", "Huevos de gallina", "Lácteos y huevos", "unidad", 30.0,
      cr=Q("huevo gallina", include=r"huevo", exclude=r"codorniz|pascua|chocolate|kinder|pasta|liquid|polvo|clara|cocid|batidora|cortador|molde|sorpresa|mayonesa|fideo|tallarin", category=r"/huevo/"),
      ru=Q("яйцо куриное", include=r"яйц", exclude=r"перепел|шоколад|киндер|пасхал|лапш|макарон|майонез|сюрприз|для окраш|красител|желток|белок|жидк|сух|игрушк|утин"),
      peso_unidad_kg=0.063, notas="peso_unidad_kg = peso promedio de 1 huevo (para cartones vendidos por kilo)"),
    B("queso", "Queso mozzarella", "Lácteos y huevos", "kg", 0.5,
      cr=Q("queso mozzarella", include=r"mozz?arell?a", exclude=r"palito|stick|pizza|empanad|lasagn|sandwich|snack|tequen|fresca bocon|light|bebe|perlas|crema|trozo de|cherry|bocconcini|ensalada|pan|vegan", category=r"queso"),
      ru=Q("сыр моцарелла", include=r"моцарелл", exclude=r"палочк|в панир|пицц|сэндвич|снек|шарик|чильеджин|черри|бокончин|веган|растит|ломтик.*соус|салат|вяле|лаваш|хачапур|бурат")),
    B("mantequilla", "Mantequilla", "Lácteos y huevos", "kg", 0.25,
      cr=Q("mantequilla", include=r"^mantequilla", exclude=r"mani|cacahuate|almendra|untable con|ajo|galleta|sabor|light|margarina|vegetal|ghee|clarificad|marañon|maranon|cacao|corporal|crema de|palomitas|aceite", category=r"mantequilla|margarina"),
      ru=Q("масло сливочное", include=r"^масло.*сливоч|^сливочное масло", exclude=r"спред|растит|подсолн|шоколад|топлен|гхи|с чесноком|с зеленью|с мед|арахис|орех|ваниль|соленое|бутерброд|сливочно-растит")),
    B("yogurt", "Yogur", "Lácteos y huevos", "kg", 1.0,
      cr=Q("yogurt", include=r"^yogh?urt|^yogur", exclude=r"griego|kefir|liquido.*bebible|alimento|perro|gato|helado|congelad|cereal|granola|galleta|bebe|infantil|cubierto|pasas|mani|almendra|protein|sin lactosa|deslactos|light|0%|vegano|coco|soya|almendra|probiotico", category=r"yogurt"),
      ru=Q("йогурт", include=r"^йогурт", exclude=r"греческ|кефир|растит|овсян|кокос|соев|детск|для детей|глазиров|морожен|печен|десерт|без лактоз|безлактоз|0%|протеин|высокобелк|творож|батончик|шоколад")),
    B("crema_acida", "Natilla / crema ácida", "Lácteos y huevos", "kg", 0.5,
      cr=Q("natilla", include=r"^natilla|crema acida|crema agria", exclude=r"light|vegetal|sin grasa|dulce|postre|vainilla|chocolate|caramelo|helado|deslactos|0%", category=r"natilla|crema"),
      ru=Q("сметана", include=r"^сметан", exclude=r"продукт|растит|соус|с зеленью|чесноч|вкус|десерт|безлактоз|заменит|напиток|морожен|крем")),

    # ------------------------------------------------------------ Carnes y embutidos
    B("pollo_pechuga", "Pechuga de pollo", "Carnes y embutidos", "kg", 3.0,
      cr=Q("pechuga de pollo", include=r"pechuga", exclude=r"empaniz|nugget|apanad|cocid|ahumad|jamon|salchich|embutid|deli|fiambre|tender|dedos|crispy|sopa|caldo|pavo|gato|perro|alimento|sandwich|lunch|rodaja|tajada|rebanad|sazonad|marinad|precocid|congelad.*empan|frita|bbq|teriyaki|parrilla|fajita|tiras|cubos", category=r"pollo|carne|ave"),
      ru=Q("филе грудки куриное", include=r"(филе|грудк).*(кур|цыпл|бройл)|(кур|цыпл|бройл).*(филе|грудк)", exclude=r"пюре|смесь|maggi|приправ|копчен|варен|вялен|в панир|наггетс|котлет|шашлык|маринад|колбас|сосис|рулет|ветчин|паштет|пельмен|салат|корм|кошек|собак|шаурм|сэндвич|ролл|запечен|гриль|бедр|голен|крыл|окорок|фарш|суп|чипс|джерки|стрипс|в соус|в тесте|в кляре|снек|бастурм|бульон|сувид|су-вид|рубленн|пирож")),
    B("carne_molida", "Carne molida de res", "Carnes y embutidos", "kg", 2.0,
      cr=Q("carne molida", include=r"molid", exclude=r"cerdo|pollo|pavo|mixta|soya|vegetal|vegan|tortas|hamburgues|albondig|empanad|lasagn|chorizo|gato|perro|cocid|condimentad|picadillo|sazonad|especias", category=r"res|carne"),
      ru=Q("фарш говяжий", include=r"фарш.*говяж|говяж.*фарш|фарш.*из говядины", exclude=r"свин|кур|индей|домашн|растит|котлет|пельмен|тефтел|бургер|консерв|корм|кошек|собак|голубц|перец фарширован|блин|ассорти|баран")),
    B("salchichas", "Salchichas", "Carnes y embutidos", "kg", 0.5,
      cr=Q("salchicha", include=r"^salchich", exclude=r"coctel|pavo|pollo|vegan|vegetal|soya|perro caliente pan|pan|lata|gato|perro\b|salchichon|chorizo|sopa|ahumad|parrill|jumbo|queso|chile|picante", category=r"salchich|embutid"),
      ru=Q("сосиски", include=r"^сосиск", exclude=r"в тесте|кур|индей|для гриля|гриль|баварск|охотн|с сыром|молочн.*детск|детск|растит|веган|копчен|корм|кошек|собак|хот-дог|хот дог|ассорти|в панир|в беконе|сливочн.*кур")),
    B("jamon", "Jamón (rebanado)", "Carnes y embutidos", "kg", 0.5,
      cr=Q("jamon", include=r"^jamon", exclude=r"pavo|pollo|serrano|iberic|prosciutto|parma|crudo|ahumado|vegan|vegetal|pizza|sandwich|empanad|croqueta|queso|pierna|entero|navide|glaseado|desmechado|bacon|tocineta", category=r"jamon|embutid|deli"),
      ru=Q("ветчина", include=r"^ветчин", exclude=r"кур|индей|сыров|прошутто|пармск|хамон|испанск|копчен|в оболочк.*детск|детск|растит|веган|рулет|пицц|сэндвич|омлет|блин|салат|консерв|корм|сыр|запечен|из грудки")),

    # ------------------------------------------------------------ Panadería
    B("pan", "Pan blanco de molde", "Panadería", "kg", 2.0,
      cr=Q("pan cuadrado blanco", include=r"^pan\b", exclude=r"integral|multigrano|avena|centeno|linaza|dulce|hamburgues|hot ?dog|perro|bollito|tostado|molido|rallado|pita|arabe|baguette|tortilla|sin gluten|keto|chia|cereal|maiz|ajo|queso|mantequilla|pasas|frances|bimbollos|baston|mini|croissant|danes|rosca|naturalmente|cuadrado.*(trigo entero|integral)|light|semillas|zero|proteina|masa madre|brioche", category=r"pan"),
      ru=Q("хлеб тостовый;хлеб пшеничный;батон нарезной", include=r"^хлеб.*(тост|пшенич)|тостов.*хлеб|^батон.*нарезн", exclude=r"зерн|цельнозерн|ржан|отруб|злак|солод|без глют|кето|протеин|бородин|бездрожж|с семенами|с отрубями|кукуруз|мультизлак|гриль|для сэндвич.*зерн")),

    # ------------------------------------------------------------ Frutas y verduras
    B("banano", "Banano", "Frutas y verduras", "kg", 3.0,
      cr=Q("banano", include=r"^banano", exclude=r"chip|seco|deshidrat|verde|harina|pure|colado|lata|yogurt|helado|batido|bebida|galleta|pan|360|bolsa de 5", category=r"banano|fruta"),
      ru=Q("бананы", include=r"^банан", exclude=r"вялен|сушен|чипс|мюсли|йогурт|пюре|сок|нектар|напиток|десерт|снек|мини|беби|baby|зелен|конфет|батончик|пастил|морожен"),
      peso_unidad_kg=0.15),
    B("manzana", "Manzana", "Frutas y verduras", "kg", 2.0,
      cr=Q("manzana", include=r"^manzana", exclude=r"jugo|pure|compota|seca|deshidrat|chip|vinagre|te |sidra|mermelada|galleta|bebida|colado|lata|gelatina|pie|pastel|aroma|shampoo|jabon|fresco|nectar|caramelo|canela|saborizad", category=r"manzana|fruta"),
      ru=Q("яблоки", include=r"^яблок", exclude=r"сок|пюре|нектар|сушен|чипс|джем|повидл|уксус|сидр|пастил|мармелад|компот|печен|пирог|вялен|сухоф|напиток|десерт|снек|морс|в карамел|запечен"),
      peso_unidad_kg=0.2),
    B("papa", "Papa", "Frutas y verduras", "kg", 3.0,
      cr=Q("papa", include=r"^papa\b", exclude=r"frita|chip|tostada|pure|congelad|hash|bastones|tortilla|lata|harina|pringles|ondulada|wedges|sazonad|deshidrat|horneada|snack|sabor|dulce|camote|papaya|papas fritas|crocante|picante|limon|queso|cebolla|natural kids|baby|bolsa.*gr", category=r"papa|verdura|tuberculo|vegetal"),
      ru=Q("картофель", include=r"^картоф|^картошк", exclude=r"пастериз|вакуум|фри|чипс|пюре|по-деревенск|по деревенск|дольк|замор|хлопь|крахмал|сушен|запечен|жарен|печен|молод.*мини|снек|гарнир|котлет|драник|вареник|пирож|зраз|салат|в мундир|сладк|батат|бэби|беби|мини")),
    B("tomate", "Tomate", "Frutas y verduras", "kg", 2.0,
      cr=Q("tomate", include=r"^tomate", exclude=r"salsa|pasta|pure|lata|seco|deshidrat|cherry|perita|uva|jugo|concentrad|ketchup|sopa|triturad|pelado|en cubos|pizza|frito|polvo|cubito|caldo|condimento|semilla|organic|hidropon|bebida", category=r"tomate|verdura|vegetal|hortaliz"),
      ru=Q("томаты", include=r"^томат|^помидор", exclude=r"green ribbon|очищен|зелен|черри|сливк|паста|соус|сок|кетчуп|консерв|маринов|солен|вялен|сушен|в собств|пюре|резан|протерт|дольк|бакин|розов.*сладк|коктейл|мини|на ветке|сливовид|желт|бурый|оранж|аджик")),
    B("cebolla", "Cebolla", "Frutas y verduras", "kg", 1.0,
      cr=Q("cebolla", include=r"^cebolla", exclude=r"morada|roja|perla|verde|cebollin|deshidrat|polvo|sal|caramel|frita|aros|crujiente|sopa|salsa|dip|en escabeche|encurtid|organic|amarilla dulce|blanca dulce|cubos|picada|congelad|ajo y", category=r"cebolla|verdura|vegetal|hortaliz"),
      ru=Q("лук репчатый", include=r"^лук", exclude=r"зелен|порей|красн|фиолет|ялт|шалот|сушен|жарен|маринов|чипс|кольца|приправ|фри|батун|слизун|пер|сладк|белый")),
    B("zanahoria", "Zanahoria", "Frutas y verduras", "kg", 1.0,
      cr=Q("zanahoria", include=r"^zanahoria", exclude=r"baby|rallad|picad|cubos|en tiras|julian|congelad|jugo|lata|pastel|queque|torta|bebe|colado|pure|organic|mixta|mezcla|arco iris|ensalada|bastones", category=r"zanahoria|verdura|vegetal|hortaliz"),
      ru=Q("морковь", include=r"^морков", exclude=r"отварн|вакуум|по-корейск|по корейск|корейск|тертая|терт|сок|пюре|салат|мини|беби|бэби|замор|резан|соломк|чипс|сушен|маринов|детск|кубик|мытая.*мини")),
    B("limon", "Limón", "Frutas y verduras", "kg", 0.5,
      cr=Q("limon", include=r"^limon", exclude=r"jugo|te |sal|pimienta|jabon|lavaplatos|desinfect|aroma|limonada|galleta|gaseosa|refresco|caramelo|helado|mermelada|aderezo|salsa|concentr|bebida|pie|esencia|limpiador|pastilla|ambientador|zest|polvo|deshidrat|en conserva|real|lima", category=r"limon|fruta|citric"),
      ru=Q("лимоны", include=r"^лимон", exclude=r"имбир|протерт|сок|чай|напиток|лимонад|джем|конфет|мармелад|кислота|пирог|кекс|вафл|печен|цукат|сушен|вялен|сироп|эссенц|ароматиз|сбор|леденц|лайм|соус|пастил|морожен|газ|вода"),
      peso_unidad_kg=0.1),
    B("repollo", "Repollo", "Frutas y verduras", "kg", 1.0,
      cr=Q("repollo", include=r"^repollo", exclude=r"morado|rojo|picado|rallado|ensalada|curtido|chino|bruselas|kimchi|en tiras|mezcla|organic|baby|congelad", category=r"repollo|verdura|vegetal|hortaliz"),
      ru=Q("капуста белокочанная", include=r"^капуст.*белокоч|^капуста$|^капуста свеж", exclude=r"квашен|маринов|салат|морск|цветн|брокк|пекин|краснокоч|савой|брюссел|кольраб|тушен|голубц|пирож|резан|шинкован|замор")),
    B("naranja", "Naranja", "Frutas y verduras", "kg", 2.0,
      cr=Q("naranja", include=r"^naranja", exclude=r"jugo|nectar|refresco|gaseosa|te |mermelada|confitada|deshidrat|caramelo|helado|galleta|bebida|aroma|esencia|concentr|gelatina|cascara|polvo|sabor|zest|pastel|queque|torta|limpiador", category=r"naranja|fruta|citric"),
      ru=Q("апельсины", include=r"^апельсин", exclude=r"сок|нектар|напиток|джем|конфет|мармелад|цукат|сушен|вялен|сироп|эссенц|ароматиз|чай|газ|вода|морожен|пастил|печен|кекс|мандарин|красн"),
      peso_unidad_kg=0.2),

    # ------------------------------------------------------------ Bebidas
    B("agua", "Agua embotellada", "Bebidas", "L", 10.0,
      cr=Q("agua", include=r"^agua\b", exclude=r"gasificad|con gas|mineral con|saborizad|sabor|tonica|coco|micelar|oxigenad|bendita|destilad|termal|colonia|perfum|limon|fresa|vitamin|electrol|hidrat|soda|maracuya|pepino|jamaica|horchata|ardiente|oxigenada|piscina|bebe|sanitaria|tabletas|filtro|dispensador|dulce|florida|rosas", category=r"agua"),
      ru=Q("вода питьевая;вода негазированная", include=r"^вода", exclude=r"(?<!не)газир|минерал.*лечеб|лечеб|ароматиз|со вкусом|вкус|лимон|клубн|огурец|детск|для детей|кокос|тоник|туалетн|мицелляр|термальн|парфюм|дистилл|кислородн|для утюг|розов|цветочн|сладк|напиток|кола|вишн|груш|малин|мандар|персик|ягод|мохито|ice|zero")),
    B("cola", "Refresco de cola", "Bebidas", "L", 4.0,
      cr=Q("coca cola", include=r"cola", exclude=r"zero|light|sin azucar|diet|vainilla|cereza|cafe|limon|lata.*mini|vidrio retornable|retornable|granola|colageno|colador|colado|pegamento|cola de|chocola", category=r"refresco|gaseosa|bebida"),
      ru=Q("кола", include=r"кола|cola", exclude=r"zero|зеро|без сахара|лайт|light|диет|ванил|вишн|кофе|лимон|лайм|пломбир|школа|шоколад|колбас|колас|кольраб|колос|кока-кол.*стекл|с соком|сироп|конфет|мармелад|напиток.*кокос")),
    B("jugo_naranja", "Jugo de naranja", "Bebidas", "L", 2.0,
      cr=Q("jugo de naranja", include=r"^(jugo|nectar|bebida).*naranja", exclude=r"zanahoria|mango|pina|fresa|mandarina|polvo|concentrad|para preparar|tang|light|sin azucar|zero|bebe|infantil|cajita|congelad|zumo.*sachet|energ|te |avena|leche|yogurt", category=r"jugo|nectar|bebida"),
      ru=Q("сок апельсиновый", include=r"^(сок|нектар).*апельсин", exclude=r"морков|манго|ананас|клубн|мандарин|яблок|грейпфр|детск|для детей|с мякот.*тыкв|тыкв|смузи|напиток|лимон|персик|мульти|банан|виноград|концентрат|сироп|газ")),
    B("cerveza", "Cerveza", "Bebidas", "L", 3.0,
      cr=Q("cerveza", include=r"^cerveza", exclude=r"sin alcohol|0[.,]0|cero|0%|michelada|vaso|jarra|kit|abridor|enfriador|regalo|pack.*vaso|limon|light|sabor|ipa|stout|porter|artesanal|trigo|ale|lager premium importada|radler|shandy|chelada|tequila|ginger", category=r"cerveza"),
      ru=Q("пиво светлое", include=r"^пиво.*светл|^пиво", exclude=r"безалког|0[.,]0|0%|нефильтр|темн|пшенич|ipa|эль|стаут|портер|вишн|крафт|сидр|пивн.*напиток|вкус|лимон|грейпфр|радлер|медов|бокал|кружк|закуск|орех|чипс|сухар")),

    # ------------------------------------------------------------ Limpieza del hogar
    B("detergente", "Detergente para ropa (polvo)", "Limpieza", "kg", 1.0,
      cr=Q("detergente en polvo", include=r"^detergente", exclude=r"liquid|capsul|pods|gel|lavaplatos|platos|vajilla|bebe|ropa de bebe|suavizante|quitamanchas|desengras|multiusos|pisos|paño|toallit|barra|jabon en barra|crema|lavavajilla|automatico.*vajilla", category=r"detergente|ropa"),
      ru=Q("стиральный порошок", include=r"порош", exclude=r"жидк|гель|капсул|детск|для детск|пятновывод|отбелив|кондиционер|для посуд|посудомо|чистящ|для плит|сухое молоко|какао|горчичн|зубн|пекарск|разрыхлит|для ванн|соль|таблетк|ручн.*детск|для шерст|для черн|для цветн.*детск")),
    B("lavaplatos", "Lavaplatos líquido", "Limpieza", "L", 0.5,
      cr=Q("lavaplatos liquido", include=r"lavaplatos|lava ?platos|lavavajilla", exclude=r"crema|pasta|barra|capsul|pastilla|tableta|automatic|maquina|esponja|guante|cepillo|repuesto de esponja|escurridor|rack|paño|abrillantador|sal para|polvo", category=r"lavaplatos|lavavajilla|platos|cocina|limpieza"),
      ru=Q("средство для мытья посуды", include=r"(средств|гель|жидк|бальзам).*для.*посуд|для мытья посуды", exclude=r"посудомо|таблетк|капсул|порош|соль|ополаск|губк|щетк|перчат|детск|для детской|концентрат.*таблет|автомат|блеск|освежит|салфет|ерш|сушилк|паста")),
    B("cloro", "Cloro / blanqueador", "Limpieza", "L", 1.0,
      cr=Q("cloro", include=r"^cloro|blanqueador", exclude=r"gel|tabletas|pastillas|piscina|ropa de color|sin cloro|para ropa color|spray|toallit|multiusos|limpiador|desinfectante de manos|en polvo|granulad|gas|aerosol|aroma|lavanda|limon|floral|fragancia", category=r"cloro|blanqueador|limpieza"),
      ru=Q("белизна", include=r"белизн|отбелив.*хлор|хлорн", exclude=r"гель|таблетк|бассейн|для цветн|порош|салфет|спрей|аэрозол|паста|зубн|кислород|оптическ|для белья.*гранул|жемчуг|без хлора|антибакт.*для рук|ароматиз|с ароматом")),
    B("papel_higienico", "Papel higiénico", "Limpieza", "unidad", 8.0,
      cr=Q("papel higienico", include=r"^papel higienico", exclude=r"humedo|toallit|panuelo|servillet|toalla de cocina|jumbo|institucional|dispensador|porta|soporte|wet|facial|bebe|interfoliado|hoja sencilla institucional", category=r"papel higienico"),
      ru=Q("туалетная бумага", include=r"туалетн.*бумаг|бумаг.*туалетн", exclude=r"влажн|салфет|полотенц|платоч|держател|диспенсер|для диспенсер|листов|детск|косметичес|освежит|бумажн.*полотен|z-сложен|втулк.*без.*сменн")),

    # ------------------------------------------------------------ Higiene personal
    B("pasta_dental", "Pasta dental", "Higiene personal", "kg", 0.15,
      cr=Q("pasta dental", include=r"^(pasta|crema) dental", exclude=r"nino|kids|infantil|bebe|junior|cepillo|kit|enjuague|hilo|blanqueador.*kit|sensibilidad pro|pro-?alivio|repair|clinical|carbon|natural organic|viaje|mini|estuche|regalo|combo.*cepillo", category=r"pasta dental|crema dental|cuidado oral|dental"),
      ru=Q("зубная паста", include=r"^зубн.*паст|^паста зубн", exclude=r"детск|для детей|kids|junior|щетк|набор|ополаск|нить|отбелив.*полоск|гель для|порошок|пенка|таблетк|мини|дорожн|подарочн|для брекет|для чувствит.*профи")),
    B("jabon", "Jabón de tocador (barra)", "Higiene personal", "kg", 0.3,
      cr=Q("jabon de tocador", include=r"^jabon", exclude=r"liquid|ropa|lavaplatos|platos|intimo|bebe|nino|infantil|antibacterial gel|gel|espuma|repuesto|dispensador|jabonera|exfoliante.*facial|facial|azufre|carbon|glicerina artesanal|avena coloidal|medicad|hotel|regalo|kit|barra para ropa|en polvo|detergente|lavar|perro|mascota|azul|crema|neutro.*ropa", category=r"jabon|bano|cuidado personal|higiene"),
      ru=Q("мыло туалетное", include=r"^мыло", exclude=r"пенк|\d+ ?мл|жидк|хозяйств|для рук.*дозатор|дозатор|детск|для детей|интим|пена|гель|скраб|ручной работы|ароматич.*подар|подарочн|набор|мыльниц|дегтярн|для стир|для белья|сменн|запасн|кремов.*жидк|пузыр|мыльн|косметич.*маск|ароматерап")),
    B("champu", "Champú", "Higiene personal", "L", 0.4,
      cr=Q("shampoo", include=r"^(shampoo|champu)", exclude=r"nino|kids|infantil|bebe|perro|gato|mascota|alfombra|auto|carro|seco|matizador|violeta|tinte|color.*kit|anticaspa medicad|keratina.*tratamiento|mini|viaje|sachet|sobre|regalo|kit|acondicionador|2 en 1 bebe|tratamiento|ampolla|mascarilla|crema para peinar", category=r"shampoo|champu|cabello"),
      ru=Q("шампунь", include=r"^шампун", exclude=r"детск|для детей|kids|для собак|для кошек|для животн|ковр|автомоб|сух|оттеноч|тонир|бальзам|кондицион|маск|набор|подарочн|мини|саше|пробник|дорожн|от вшей|педикул|для бород|сыворотк|флюид|спрей|масло для")),
    B("desodorante", "Desodorante", "Higiene personal", "unidad", 1.0,
      cr=Q("desodorante", include=r"^desodorante|antitranspirante", exclude=r"pies|calzado|zapato|ambiental|auto|carro|bano|inodoro|mascota|perro|gato|nino|kids|kit|regalo|estuche|set|pack.*2|2 pack|duo|combo|mini|viaje|toallit|refrigerador|refrigeradora|nevera|alfombra|ropa|basurero", category=r"desodorante|antitranspirante|cuidado personal"),
      ru=Q("дезодорант", include=r"^дезодорант|^антиперспирант", exclude=r"для ног|для обуви|обув|освежит|для дома|автомоб|для туалет|детск|набор|подарочн|мини|дорожн|салфет|холодильн|для животн|для белья|интим|кристалл|2 шт|2шт")),
]

BASKET_BY_ID = {item.id: item for item in BASKET}
CATEGORIAS = list(dict.fromkeys(item.categoria for item in BASKET))
