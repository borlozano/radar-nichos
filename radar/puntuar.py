"""Limpia los vídeos, puntúa los nichos y elige temas nuevos que explorar."""
import datetime as dt
import math
import re
import sys
from collections import defaultdict
from statistics import median

from radar.comun import exploracion_activa, guardar, leer, lista_nichos, ruta, simplificar, slug
from radar.estilos import resumen as resumen_estilos

FORMATOS = ("largo", "short")
# Visitas/día que equivalen a 0 y a 100 puntos de demanda (escala logarítmica).
ESCALA = {"largo": (10, 50000), "short": (30, 300000)}
PRUEBAS_IA = 5           # vídeos con IA o animación necesarios para saber si a ese tipo de vídeo le va bien
PESO_IA = 0.65           # lo que pesa su resultado frente al interés general por el tema
MINIMO = 3               # con menos vídeos no se puntúa
SEMANAS_TENDENCIA = 4    # histórico necesario para hablar de tendencia
ENFRIAMIENTO = 8         # semanas sin repetir un tema descartado

VACIAS = set("""a al algo ante asi aun como con cual cuando de del desde donde dos el ella ellos en era es esa ese years ago year anos hace 
esta este esto estos fue ha han hasta hay la las le lo los mas me mi muy nadie no nos o para pero por porque que quien
se ser si sin sobre son su sus te tu tus un una uno y ya the a an and are as at be but by can did do does for from had
has have he her his how i if in into is it its just my no not of on one or our out over she so than that their them
they this to too up us was we were what when where which who why will with you your video videos shorts short viral
fyp parati youtube youtubeshorts shortsvideo trending documental documentary completo full historia history story facts
every day days explained explicado explicada explicadas what happens happen pasaria datos curiosidades new nuevo ever never most top parte part episodio episode ai ia shortsfeed ytshorts reels tiktok""".split())
MARCAS_ES = set("el la los las de del que en por para con una un se su como mas es y lo al fue".split())
MARCAS_EN = set("the of and to in is that for with how what why this you your are was were it from on".split())
# Palabras con grafía portuguesa: ninguna existe en español.
SENAL_PT = re.compile(r"[ãõçêôà]|\b(é|uma|umas|história|histórias|império|impérios|muito|foi|isso|seu|sua|pela|pelo|"
                      r"mistérios|ciência|terríveis|incríveis|quem|veja)\b")
MARCAS_SOLO_ES = {"el", "los", "las", "la", "del", "y", "en", "una"}
MARCAS_OTROS = [set(x.split()) for x in (
    "der das und ist nicht ein eine wollte aber mit für sie ich wie warum",
    "les des est une dans pourquoi avec sur vous qui pas cette",
    "hai ka ke ki ho gaye aur kya nahi mein yeh kyun aapka",
    "yang dan di ini itu dengan untuk tidak adalah kenapa",
    "il di che non della sono perché gli nel questo")]
PISTAS_IA = re.compile(
    r"\b(ai[ -]?(generated|video|animation|film|art|history|story|movie|documentary)|made with ai|generated (by|with) ai|"
    r"(hecho|creado|generado|generada|creada|animado|recreado)s? (con|por) (la )?(ia|inteligencia artificial)|"
    r"(video|imagenes|animacion|arte) (con|de|por) ia|midjourney|kling ai|runwayml|sora ai|veo ?3|heygen|"
    r"aivideo|aigenerated|aiart|inteligenciaartificial|videoia|iavideo)\b")


def subs_fiables(v):
    """Suscriptores, o None si la cifra puede estar cortada (vídeos firmados por varios canales, recogidos sin ese dato)."""
    subs = v.get("numberOfSubscribers")
    if not isinstance(subs, (int, float)) or subs <= 0:
        return None
    if not v.get("firmas") and subs < 1000 and (v.get("viewCount") or 0) > subs:
        return None
    return int(subs)


def completar(bruto, detalles):
    """Sustituye las fichas repetidas por su versión más completa, sin perder la búsqueda de origen."""
    return [dict(detalles[v["id"]], input=v.get("input")) if v.get("id") in detalles else v for v in bruto]


def busquedas_retiradas(bruto, nichos):
    """Un tema en prueba puede salir de la lista después de escanearlo: sus vídeos siguen valiendo, porque el tema lo decide la clasificación."""
    conocidas = {simplificar(n[i]).strip() for n in nichos for i in ("es", "en") if n.get(i)}
    idiomas = defaultdict(list)
    for v in bruto:
        frase = simplificar(v.get("input")).strip()
        if frase and frase not in conocidas:
            idiomas[frase].append(str(v.get("idioma_audio") or "")[:2])
    return [{"id": "retirada", "es" if x.count("es") > x.count("en") else "en": frase} for frase, x in idiomas.items()]


def fecha_de(texto):
    try:
        d = dt.datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def otro_idioma(titulo):
    """Ni español ni inglés: otro alfabeto, vietnamita, alemán, francés, hindi en letras latinas..."""
    letras = [c for c in titulo if c.isalpha()]
    if sum(ord(c) > 0x24F and not 0x1E00 <= ord(c) <= 0x1EFF for c in letras) * 4 > len(letras):
        return True
    if re.search(r"[ạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹđơưßşğı]", titulo.lower()):
        return True
    palabras = re.findall(r"[^\W\d_]+", titulo.lower())
    return any(sum(p in m for p in palabras) >= 2 for m in MARCAS_OTROS)


def idioma_distinto(titulo, esperado):
    if otro_idioma(titulo):
        return True
    palabras = re.findall(r"[a-z]+", simplificar(titulo))
    if esperado == "es" and SENAL_PT.search(titulo.lower()) and not MARCAS_SOLO_ES & set(palabras):
        return True
    es, en = (sum(p in m for p in palabras) for m in (MARCAS_ES, MARCAS_EN))
    return en >= es + 2 if esperado == "es" else es >= en + 2


def limpiar(bruto, nichos, ahora, dias_maximos, minimas=0):
    """Convierte los datos en bruto en fichas por nicho e idioma."""
    destino = defaultdict(list)
    for n in nichos:
        for idioma in ("es", "en"):
            if n.get(idioma):
                destino[simplificar(n[idioma]).strip()].append((n["id"], idioma))
    salida, vistos, descartes = [], set(), defaultdict(int)
    for v in bruto:
        vid, visitas, fecha = str(v.get("id") or ""), v.get("viewCount"), fecha_de(v.get("date"))
        if not re.fullmatch(r"[\w-]{11}", vid) or not isinstance(visitas, (int, float)) or not fecha:
            descartes["faltan datos"] += 1
            continue
        if v.get("type") not in ("video", "shorts"):
            descartes["no es vídeo"] += 1
            continue
        dias = (ahora - fecha).total_seconds() / 86400
        if dias > dias_maximos or dias < -1:
            descartes["demasiado antiguo"] += 1
            continue
        if visitas < minimas:
            descartes["casi sin visitas"] += 1
            continue
        sitios = destino.get(simplificar(v.get("input")).strip())
        if not sitios:
            descartes["búsqueda desconocida"] += 1
            continue
        titulo = str(v.get("title") or "")[:200]
        etiquetas = [str(h) for h in (v.get("hashtags") or [])]
        subs = subs_fiables(v)
        texto = simplificar(" ".join([titulo, str(v.get("text") or ""), " ".join(etiquetas).replace("#", " ")]))
        for nicho, idioma in sitios:
            if (vid, nicho, idioma) in vistos:
                continue
            vistos.add((vid, nicho, idioma))
            # El título puede llegar traducido; las etiquetas del vídeo, no.
            portugues = idioma == "es" and sum(bool(SENAL_PT.search(e.lower())) for e in etiquetas) >= 2
            if portugues or idioma_distinto(titulo, idioma):
                descartes["otro idioma"] += 1
                continue
            salida.append({
                "id": vid, "nicho": nicho, "idioma": idioma, "titulo": titulo,
                "formato": "short" if v["type"] == "shorts" else "largo",
                "canal": str(v.get("channelName") or "")[:100],
                "visitas": int(visitas), "por_dia": visitas / max(dias, 1), "dias": round(max(dias, 0)),
                "subs": subs,
                "ia": bool(PISTAS_IA.search(texto)), "sin_ia": bool(DICE_SIN_IA.search(texto)), "etiquetas": etiquetas,
                "audio": v.get("idioma_audio"), "duracion": v.get("duration")})
    return salida, dict(descartes)


def idioma_real(v):
    """Idioma del audio si se conoce; si no, el que delata el título."""
    audio = str(v.get("audio") or "")[:2]
    if audio in ("es", "en"):
        return audio
    palabras = re.findall(r"[a-z]+", simplificar(v["titulo"]))
    es, en = (sum(p in m for p in palabras) for m in (MARCAS_ES, MARCAS_EN))
    return "es" if es > en else "en" if en > es else v["idioma"]


def recategorizar(videos, categorias):
    """El tema lo decide el contenido, no la búsqueda. Cada vídeo cuenta una sola vez.

    Devuelve los vídeos que puntúan y cuántos se quedan fuera por cada motivo.
    """
    salida, cuenta = {}, defaultdict(set)
    for v in videos:
        nicho = categorias.get(v["id"])
        if nicho in (None, "fuera", "dudoso"):
            cuenta[nicho or "sin clasificar"].add(v["id"])
            continue
        cuenta["movidos" if nicho != v["nicho"] else "confirmados"].add(v["id"])
        salida.setdefault(v["id"], dict(v, nicho=nicho, idioma=idioma_real(v)))
    return list(salida.values()), {k: len(x) for k, x in cuenta.items()}


DICE_SIN_IA = re.compile(r"\b(?:no|not|sin|without)\s+(?:made (?:by|with) )?(?:ai|ia)\b", re.I)


def marcar_ia(videos, revisados, estilos):
    """aspecto_ia: si / posible / no, y None si nadie lo ha mirado. Solo los dos primeros sirven de ejemplo o suman en Canales pequeños."""
    for v in videos:
        v["aspecto_ia"] = "no" if v.get("sin_ia") else revisados.get(v["id"], "no" if estilos.get(v["id"]) in ("presentador", "imagen-real") else None)
    return videos


def reproducible(v):
    return v.get("aspecto_ia") in ("si", "posible")


def destaca(v):
    return bool(v["subs"] and v["visitas"] >= 1000 and v["visitas"] > v["subs"])


def nota_demanda(videos, formato):
    if len(videos) < MINIMO:
        return None
    bajo, alto = ESCALA[formato]
    m = max(median(v["por_dia"] for v in videos), 1)
    return max(0, min(100, 100 * math.log(m / bajo) / math.log(alto / bajo)))


def mezclar_demanda(tema, con_ia, formato):
    """Interés por el tema + resultado de los vídeos que tú podrías hacer. Sin pruebas suficientes, solo el primero."""
    propia = nota_demanda(con_ia, formato) if formato == "largo" and len(con_ia) >= PRUEBAS_IA else None
    return (tema if tema is None or propia is None else (1 - PESO_IA) * tema + PESO_IA * propia), propia


def nota_oportunidad(videos, minimo=MINIMO):
    pequenos = [v for v in videos if v["subs"] and v["subs"] <= 100000]
    if len(pequenos) < minimo:
        return None
    # Suavizado: con pocos vídeos la nota se acerca al centro. Sin tope intermedio, para
    # que se distingan los nichos: el buscador ya enseña sobre todo vídeos que han funcionado.
    proporcion = (sum(map(destaca, pequenos)) + 1) / (len(pequenos) + 2)
    return proporcion * 100


def nota_hueco(es, en, formato):
    demanda_en = nota_demanda(en, formato)
    if demanda_en is None or len(es) < MINIMO:
        return None
    fuertes = sum(1 for v in es if v["visitas"] >= 50000 or (v["subs"] or 0) >= 500000)
    return demanda_en * (1 - fuertes / len(es))


def nota_tendencia(demanda, anteriores):
    if demanda is None or len(anteriores) < SEMANAS_TENDENCIA - 1:
        return None
    ultimas = anteriores[-(SEMANAS_TENDENCIA - 1):]
    return max(0, min(100, 50 + 2.5 * (demanda - sum(ultimas) / len(ultimas))))


def confianza(n_es, n_en, exploracion):
    n = max(n_es, n_en) if exploracion else min(n_es, n_en)
    return "alta" if n >= 8 else "media" if n >= 5 else "baja"


def ejemplo(v):
    campos = ("id", "titulo", "canal", "visitas", "subs", "dias", "idioma", "nicho", "aspecto_ia")
    return dict({k: v.get(k) for k in campos}, destaca=destaca(v), minutos=round(v["duracion"] / 60) if v.get("duracion") else None)


def primeros(videos, clave, cuantos=3):
    """Los mejores según la clave, uno por canal."""
    vistos, salida = set(), []
    for v in sorted(videos, key=clave, reverse=True):
        if v["canal"] not in vistos:
            vistos.add(v["canal"])
            salida.append(ejemplo(v))
    return salida[:cuantos]


def tops(videos):
    """Los más vistos y los de canales pequeños que más superan su tamaño."""
    salida = {}
    for f in FORMATOS:
        vs = [v for v in videos if v["formato"] == f and v.get("aspecto_ia") == "si"]
        peq = [v for v in vs if v["subs"] and 100 <= v["subs"] <= 100000 and v["visitas"] >= 20000]
        salida[f] = {"vistos": primeros(vs, lambda v: v["visitas"]),
                     "sorpresas": primeros(peq, lambda v: v["visitas"] / v["subs"])}
    return salida


def duraciones(videos):
    """Éxito de los canales pequeños según la duración, solo vídeo largo."""
    salida = []
    for nombre, a, b in (("Menos de 8 min", 0, 480), ("8 a 20 min", 480, 1200), ("20 a 60 min", 1200, 3600), ("Más de 1 hora", 3600, 1e9)):
        vs = [v for v in videos if v["formato"] == "largo" and reproducible(v) and v.get("duracion") and a <= v["duracion"] < b
              and v["subs"] and v["subs"] <= 100000]
        salida.append({"nombre": nombre, "n": len(vs), "exitos": sum(map(destaca, vs))})
    return salida

def puntuar(videos, nichos, pesos, historico):
    grupos = defaultdict(list)
    for v in videos:
        grupos[v["nicho"], v["formato"], v["idioma"]].append(v)
    resultado = []
    for n in nichos:
        for formato in FORMATOS:
            es, en = grupos[n["id"], formato, "es"], grupos[n["id"], formato, "en"]
            todos = es + en
            d_es, d_en = nota_demanda(es, formato), nota_demanda(en, formato)
            # Publicas en español: pesa más, pero el inglés avisa de lo que viene.
            if d_es is not None and d_en is not None:
                demanda = 0.6 * d_es + 0.4 * d_en
            else:
                demanda = d_es if d_es is not None else d_en
            con_ia = [v for v in todos if reproducible(v)]
            demanda_tema = demanda
            demanda, demanda_ia = mezclar_demanda(demanda_tema, con_ia, formato)
            previas = [s["demanda"][n["id"]][formato] for s in historico
                       if s["demanda"].get(n["id"], {}).get(formato) is not None]
            notas = {"demanda": demanda, "oportunidad": nota_oportunidad(con_ia, 1) if formato == "largo" else nota_oportunidad(todos),
                     "hueco": nota_hueco(es, en, formato), "tendencia": nota_tendencia(demanda_tema, previas),
                     "facilidad": (n["facilidad_ia"] - 1) * 25, "ingresos": (n["ingresos"] - 1) * 25}
            total = None
            if demanda is not None:
                validas = {k: x for k, x in notas.items() if x is not None}
                total = sum(x * pesos[k] for k, x in validas.items()) / sum(pesos[k] for k in validas)
            resultado.append({
                "id": n["id"], "nombre": n["nombre"], "tema": n["tema"], "formato": formato,
                "exploracion": bool(n.get("exploracion")), "aviso": n.get("aviso"),
                "busquedas": {i: n[i] for i in ("es", "en") if n.get(i)},
                "total": None if total is None else round(total),
                "notas": {k: None if x is None else round(x, 1) for k, x in notas.items()},
                "demanda_tema": None if demanda_tema is None else round(demanda_tema, 1),
                "demanda_ia": None if demanda_ia is None else round(demanda_ia, 1),
                "pruebas": formato != "largo" or len(con_ia) >= PRUEBAS_IA,
                "demanda_es": None if d_es is None else round(d_es, 1),
                "demanda_en": None if d_en is None else round(d_en, 1),
                "mediana_dia": round(median(v["por_dia"] for v in todos)) if todos else None,
                "n_es": len(es), "n_en": len(en),
                "confianza": confianza(len(es), len(en), n.get("exploracion")),
                "pct_ia": round(100 * sum(v["ia"] for v in todos) / len(todos)) if todos else None,
                "n_ia": sum(v.get("aspecto_ia") == "si" for v in todos), "n_posible": sum(v.get("aspecto_ia") == "posible" for v in todos),
                "mediana_ia": round(median(v["por_dia"] for v in con_ia)) if len(con_ia) >= 3 else None,
                "vistos": primeros([v for v in con_ia if v["aspecto_ia"] == "si"], lambda v: v["visitas"]),
                "ejemplos": primeros([v for v in con_ia if v["aspecto_ia"] == "posible"], lambda v: v["visitas"])})
    return resultado


def candidatos(videos, nichos, probados, semana):
    """Expresiones que se repiten en los vídeos que destacan, en al menos 3 canales distintos."""
    usados = " | ".join(simplificar(n[i]) for n in nichos for i in ("es", "en", "otra_es", "otra_en") if n.get(i))
    raices_usadas = set(re.findall(r"[a-z0-9]{4,}", usados))
    canales, fuerza = defaultdict(set), defaultdict(float)
    for v in {v["id"]: v for v in videos if destaca(v)}.values():
        palabras = re.findall(r"[a-z0-9ñ]+", simplificar(v["titulo"]))
        frases = {" ".join(p) for p in zip(palabras, palabras[1:])
                  if not any(x in VACIAS or len(x) < 3 or x.isdigit() for x in p)}
        for f in frases:
            canales[f, v["idioma"]].add(v["canal"])
            fuerza[f, v["idioma"]] += math.log10(v["por_dia"] + 1)
    salida = []
    for (frase, idioma), c in canales.items():
        if len(c) < 3 or set(frase.split()) & raices_usadas:
            continue
        if semana - probados.get("exp-" + slug(frase), -999) < ENFRIAMIENTO:
            continue
        salida.append((len(c), fuerza[frase, idioma], frase, idioma))
    return [{"termino": f, "idioma": i, "canales": c} for c, _, f, i in sorted(salida, reverse=True)]


def rotar(activos, resultado, nuevos, probados, semana):
    """Los temas flojos salen, los buenos se quedan y los huecos se rellenan."""
    mejor = {}
    for r in resultado:
        if r["total"] is not None:
            mejor[r["id"]] = max(mejor.get(r["id"], 0), r["total"])
    fijos = [mejor[r["id"]] for r in resultado if not r["exploracion"] and r["id"] in mejor]
    corte = median(fijos) if fijos else 0
    activos = [dict(a, semanas=a["semanas"] + 1) for a in activos]
    activos.sort(key=lambda a: mejor.get(a["id"], -1), reverse=True)
    salen = [a for a in activos if mejor.get(a["id"], -1) < corte]
    if not salen and activos and activos[-1]["semanas"] >= 4:
        salen = [activos[-1]]
    salen = salen[::-1][:len(nuevos)]       # nadie sale si no hay quien entre
    fuera = {a["id"] for a in salen}
    quedan = [a for a in activos if a["id"] not in fuera]
    entran = [{"id": "exp-" + slug(c["termino"]), "termino": c["termino"], "idioma": c["idioma"], "semanas": 0}
              for c in nuevos[:len(salen)]]
    return {"semana": semana, "activos": quedan + entran, "entran": [e["termino"] for e in entran],
            "salen": [a["termino"] for a in salen], "probados": {**probados, **{i: semana for i in fuera}}}


def estilos_por_nicho(videos, estilos):
    cuenta = defaultdict(lambda: defaultdict(int))
    for v in videos:
        if v["formato"] == "largo" and v["id"] in estilos:
            cuenta[v["nicho"]][estilos[v["id"]]] += 1
    return cuenta


def main():
    ahora = dt.datetime.now(dt.timezone.utc)
    config = leer(ruta("config", "nichos.json"))
    estado = leer(ruta("datos", "exploracion.json"), {})
    historico = leer(ruta("datos", "historico.json"), [])
    hoy = ahora.date().isoformat()
    # Si hoy ya se rotó la exploración, se repite desde el estado anterior: si no, sus temas desaparecerían.
    if estado.get("fecha") and (ahora.date() - dt.date.fromisoformat(estado["fecha"])).days < 5:
        estado = estado.get("previo") or {}
    nichos = lista_nichos(config, estado)
    bruto = leer(sys.argv[1] if len(sys.argv) > 1 else ruta("datos", "bruto.json"), [])
    bruto = completar(bruto, leer(ruta("datos", "bruto_detalles.json"), {}))
    videos, descartes = limpiar(bruto, nichos + busquedas_retiradas(bruto, nichos), ahora, config["dias_maximos_video"], config["visitas_minimas"])
    print("Vídeos útiles: %d de %d · Descartes: %s" % (len(videos), len(bruto), descartes))

    if descartes.get("búsqueda desconocida", 0) > 0.01 * len(bruto):
        raise SystemExit("Se están tirando vídeos escaneados porque su búsqueda ya no está en la lista de nichos.")
    # Lo descartado que más éxito tiene en canales pequeños: puede ser un nicho que falta.
    categorias = leer(ruta("datos", "categorias.json"), {})
    fuera = {v["id"]: v for v in videos if categorias.get(v["id"]) == "fuera" and v["formato"] == "largo" and destaca(v) and v["subs"] <= 100000 and v["visitas"] >= 100000}
    for v in sorted(fuera.values(), key=lambda v: -v["visitas"])[:10]:
        print("  Fuera, pero con éxito:", v["visitas"], v["subs"], v["titulo"][:80], "|", v["canal"][:20])
    videos, clasificacion = recategorizar(videos, leer(ruta("datos", "categorias.json"), {}))
    print("Clasificación:", clasificacion)
    if clasificacion.get("sin clasificar", 0) > 0.05 * (len(videos) + 1):
        raise SystemExit("Faltan vídeos por clasificar: usa python3 -m radar.clasificar pendientes")

    estilos = leer(ruta("datos", "estilos.json"), {})
    marcar_ia(videos, leer(ruta("datos", "ia.json"), {}), estilos)
    sin_mirar = sum(v["formato"] == "largo" and v["aspecto_ia"] is None for v in videos)
    if sin_mirar > 0.05 * len(videos):
        raise SystemExit("Hay %d vídeos largos sin revisar si parecen hechos con IA: usa python3 -m radar.laminas ia" % sin_mirar)

    # Un tema de exploración que no se ha escaneado no aparece ni se da por malo.
    con_datos = {v["nicho"] for v in videos}
    nichos = [n for n in nichos if not n.get("exploracion") or n["id"] in con_datos]
    # Repetir el escaneo en la misma semana sustituye al anterior: no cuenta como otra semana.
    historico = [s for s in historico if (ahora.date() - dt.date.fromisoformat(s["fecha"])).days >= 5]
    resultado = puntuar(videos, nichos, config["pesos"], historico)

    con_nota = {r["id"] for r in resultado if r["total"] is not None and not r["exploracion"]}
    if len(con_nota) < len(config["nichos"]) / 2:
        raise SystemExit("Muy pocos datos: solo %d nichos con nota. Se conserva el último informe." % len(con_nota))

    demanda = defaultdict(dict)
    for r in resultado:
        demanda[r["id"]][r["formato"]] = r["demanda_tema"]
    historico.append({"fecha": hoy, "demanda": demanda,
                      "total": {"%s/%s" % (r["id"], r["formato"]): r["total"] for r in resultado}})
    historico = historico[-104:]

    explorado = any(n.get("exploracion") for n in nichos)
    nuevo = estado
    if explorado:
        semana = estado.get("semana", 0) + 1
        probados = estado.get("probados", {})
        nuevo = rotar(exploracion_activa(config, estado), resultado,
                      candidatos([v for v in videos if reproducible(v)], nichos, probados, semana), probados, semana)
        nuevo["fecha"] = hoy
        nuevo["previo"] = {k: x for k, x in estado.items() if k != "previo"}
        guardar(ruta("datos", "exploracion.json"), nuevo)
    guardar(ruta("datos", "historico.json"), historico)
    estilos = leer(ruta("datos", "estilos.json"), {})
    guardar(ruta("datos", "informe.json"), {
        "estilos": resumen_estilos(videos, estilos), "tops": tops(videos), "duraciones": duraciones(videos),
        "canales": len({v["canal"] for v in videos}), "ia": {k: sum(v["formato"] == "largo" and v["aspecto_ia"] == k for v in videos) for k in ("si", "posible", "no")},
        "estilos_nicho": estilos_por_nicho(videos, estilos),
        "fecha": hoy, "semanas": len(historico), "videos": len({v["id"] for v in videos}),
        "pesos": config["pesos"], "nichos": resultado, "clasificacion": clasificacion,
        "exploracion": {"entran": nuevo.get("entran", []), "salen": nuevo.get("salen", [])},
        "evolucion": [{"fecha": s["fecha"], "total": s["total"]} for s in historico[-12:]]})
    print("Informe guardado: %d nichos con nota" % len(con_nota))


if __name__ == "__main__":
    main()
