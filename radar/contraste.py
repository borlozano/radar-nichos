"""¿Un estilo rinde de verdad más que otro, o es casualidad o mezcla de temas?

python3 -m radar.contraste dibujo-2d ia-realista
Trabaja por canal (un canal con muchos vídeos cuenta una vez) y baraja las etiquetas dentro de cada nicho e idioma.
"""
import math
import random
import sys
from collections import Counter, defaultdict
from statistics import mean, median


def por_canal(videos, estilos, a, b):
    """Una ficha por canal, nicho, idioma y estilo, con la media del logaritmo de visitas al día."""
    g = defaultdict(list)
    for v in videos:
        if v["formato"] == "largo" and estilos.get(v["id"]) in (a, b) and v["subs"] and v["subs"] <= 100000:
            g[v["canal"], v["nicho"], v["idioma"], estilos[v["id"]]].append(v)
    return [{"canal": k[0], "estrato": k[1:3], "a": k[3] == a, "log": mean(math.log10(v["por_dia"] + 1) for v in vs),
             "exito": mean(v["visitas"] >= 1000 and v["visitas"] > v["subs"] for v in vs),
             "subs": median(v["subs"] for v in vs), "n": len(vs)} for k, vs in g.items()]


def diferencia(filas, campo):
    """Diferencia media A - B dentro de cada estrato, ponderada por cuánto informa cada uno."""
    estratos = defaultdict(lambda: ([], []))
    for f in filas:
        estratos[f["estrato"]][0 if f["a"] else 1].append(f[campo])
    num = den = 0
    for x, y in estratos.values():
        if x and y:
            w = len(x) * len(y) / (len(x) + len(y))
            num += w * (mean(x) - mean(y))
            den += w
    return (num / den if den else None), den


def contraste(filas, campo, veces=4000):
    real, peso = diferencia(filas, campo)
    if real is None:
        return None
    r, extremos = random.Random(7), 0
    grupos = defaultdict(list)
    for f in filas:
        grupos[f["estrato"]].append(f)
    for _ in range(veces):
        barajadas = []
        for fs in grupos.values():
            marcas = [f["a"] for f in fs]
            r.shuffle(marcas)
            barajadas += [dict(f, a=m) for f, m in zip(fs, marcas)]
        extremos += abs(diferencia(barajadas, campo)[0]) >= abs(real) - 1e-12
    return {"diferencia": real, "peso": round(peso, 1), "p": (extremos + 1) / (veces + 1)}


def informe(videos, estilos, a, b):
    filas = por_canal(videos, estilos, a, b)
    comunes = {f["estrato"] for f in filas if f["a"]} & {f["estrato"] for f in filas if not f["a"]}
    usadas = [f for f in filas if f["estrato"] in comunes]
    v, e = contraste(usadas, "log"), contraste(usadas, "exito")
    return {"canales": Counter(a if f["a"] else b for f in filas), "comparables": Counter(a if f["a"] else b for f in usadas),
            "estratos": len(comunes), "veces_visitas": round(10 ** v["diferencia"], 2) if v else None, "p_visitas": v and round(v["p"], 3),
            "dif_exito": e and round(e["diferencia"], 2), "p_exito": e and round(e["p"], 3)}
